//! Track potentially observable NaN bits through complete packed halves.
use super::*;
use std::collections::HashSet;

impl Module {
    pub(crate) fn track_half_repair(&mut self, corrected: V, native: V) {
        if let V::Inst(i) = corrected {
            self.half_repairs.push((i, native));
        }
    }
    fn clear_half(&self, v: V, h: u32, tags: &HashSet<V>, depth: u8) -> bool {
        if let Some(k) = self.int_value(v) {
            return (k >> (h * 16)) & 65535 == 0;
        }
        if h == 1 && tags.contains(&v) {
            return true;
        }
        let V::Inst(id) = v else { return false };
        if depth == 0 {
            return false;
        }
        let zero = |x| self.clear_half(x, h, tags, depth - 1);
        match &self.insts[id as usize].op {
            Op::Cast(Cast::ZExt, x) => {
                h == 1
                    && matches!(
                        self.types[self.type_of(*x).0 as usize],
                        TypeDef::Int(1..=16)
                    )
            }
            Op::Bin(Bin::And, a, b) => zero(*a) || zero(*b),
            Op::Bin(Bin::Or | Bin::Xor, a, b) | Op::Select(_, a, b) => zero(*a) && zero(*b),
            Op::Bin(Bin::Shl, _, b) => h == 0 && self.int_value(*b) == Some(16),
            Op::Bin(Bin::LShr, _, b) => h == 1 && self.int_value(*b) == Some(16),
            _ => false,
        }
    }
    // Track the position of one *complete* potentially different NaN per path.
    // A PHI cycle can be visited once for each half. Reject unknown semantics.
    fn repair_needed(
        &self,
        id: u32,
        uses: &[Vec<u32>],
        tags: &HashSet<V>,
        branch_inputs: &HashSet<V>,
    ) -> bool {
        let mut visit = vec![(id, 0)];
        let mut seen = HashSet::new();
        while let Some((i, h)) = visit.pop() {
            if !seen.insert((i, h)) {
                continue;
            }
            let v = V::Inst(i);
            if branch_inputs.contains(&v) {
                return true;
            }
            for &user in &uses[i as usize] {
                let inst = &self.insts[user as usize];
                let op = &inst.op;
                match op {
                    Op::Call(f, args)
                        if self.funcs[*f as usize].name == "dx.op.legacyF16ToF32"
                            && matches!(args.as_slice(),[code,x] if *x==v && self.int_value(*code)==Some(131)) =>
                    {
                        continue;
                    }
                    Op::Phi(_) => visit.push((user, h)),
                    Op::Select(cond, _, _) if *cond != v => visit.push((user, h)),
                    Op::Bin(bin, a, b)
                        if matches!(self.types[inst.ty.0 as usize], TypeDef::Int(32)) =>
                    {
                        let other = if *a == v { *b } else { *a };
                        let constant = self.int_value(other);
                        let clear = || self.clear_half(other, h, tags, 6);
                        match bin {
                            Bin::Shl if *a == v && constant == Some(16) => {
                                if h == 0 {
                                    visit.push((user, 1))
                                }
                            }
                            Bin::LShr if *a == v && constant == Some(16) => {
                                if h == 1 {
                                    visit.push((user, 0))
                                }
                            }
                            Bin::And if clear() => continue,
                            Bin::And
                                if constant.is_some_and(|k| (k >> (16 * h)) & 65535 == 65535) =>
                            {
                                visit.push((user, h))
                            }
                            Bin::Or | Bin::Xor if clear() => visit.push((user, h)),
                            _ => return true,
                        }
                    }
                    Op::Cast(Cast::Trunc, _)
                        if matches!(self.types[inst.ty.0 as usize], TypeDef::Int(16)) =>
                    {
                        if h == 0 {
                            visit.push((user, 0))
                        }
                    }
                    Op::Cast(Cast::ZExt, _)
                        if matches!(self.types[inst.ty.0 as usize], TypeDef::Int(32)) =>
                    {
                        visit.push((user, h))
                    }
                    // Equal-size bitcasts, e.g. dword storage as float. Every
                    // subsequent use, including a final store, is still checked.
                    Op::Cast(Cast::Bitcast, _) => visit.push((user, h)),
                    _ => return true,
                }
            }
        }
        false
    }

    pub(crate) fn elide_half_repairs(&mut self) {
        if self.half_repairs.is_empty() {
            return;
        }
        let live = self.live();
        let mut uses = vec![Vec::new(); self.insts.len()];
        for (u, inst) in self.insts.iter().enumerate() {
            if !live[u] {
                continue;
            }
            for_each_operand(&inst.op, |v| {
                if let V::Inst(i) = v {
                    uses[i as usize].push(u as u32)
                }
            });
        }
        // Terminators are not in the instruction use lists.
        let branch_inputs: HashSet<V> = self
            .blocks
            .iter()
            .filter_map(|b| match b.term {
                Some(Term::CondBr(v, ..)) => Some(v),
                _ => None,
            })
            .collect();
        let tags: HashSet<V> = self
            .half_repairs
            .iter()
            .map(|&(id, _)| V::Inst(id))
            .collect();
        let mut remove = Vec::new();
        for &(id, bits) in &self.half_repairs {
            if live[id as usize] && !self.repair_needed(id, &uses, &tags, &branch_inputs) {
                remove.push((id, bits));
            }
        }
        if remove.is_empty() {
            return;
        }
        let zero = self.i32(0);
        for (id, native) in remove {
            self.insts[id as usize].op = Op::Bin(Bin::Or, native, zero)
        }
    }
}

#[test]
fn repair_survives_raw_observers_but_not_disjoint_pack_and_widen() {
    for (other, raw) in [(0x3c00, false), (0x10000, false), (0x3c00, true)] {
        let mut m = Module::default();
        let b = m.new_block();
        let i32t = m.int(32);
        let f32t = m.float();
        let ty = m.func_ty(f32t, vec![i32t, i32t]);
        let widen = m.function("dx.op.legacyF16ToF32", ty, Some(Attr::ReadNone), false);
        let cond = m.bool(true);
        let original = m.i32(0xfe01);
        let native = m.i32(0x7e00);
        let repaired = m.select(b, cond, original, native);
        m.track_half_repair(repaired, native);
        let shift = m.i32(16);
        let shifted = m.bin(b, Bin::Shl, repaired, shift);
        let other = m.i32(other);
        let packed = m.bin(b, Bin::Or, shifted, other);
        if raw {
            let target = m.global("raw", i32t, 3);
            m.store(b, target, packed);
        }
        let high = m.bin(b, Bin::LShr, packed, shift);
        let opcode = m.i32(131);
        let wide = m.call(b, widen, vec![opcode, high]);
        let target = m.global("wide", f32t, 3);
        m.store(b, target, wide);
        m.terminate(b, Term::Ret);

        m.elide_half_repairs();

        let V::Inst(id) = repaired else {
            unreachable!()
        };
        let kept = matches!(m.insts[id as usize].op, Op::Select(..));
        assert_eq!(kept, raw || m.int_value(other) == Some(0x10000));
    }
}
