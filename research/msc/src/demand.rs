// Inside private emit::bitcode only. The widening predicate is a measured
// Apple compiler/device contract. Do not enable on an untested target.
use super::*;
use std::collections::HashSet;

impl Module {
    pub(crate) fn tag_signed_repair(&mut self, corrected: V, native: V) -> V {
        if let V::Inst(i) = corrected {
            self.study_halves.push((i, native));
        }
        corrected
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
    fn repair_needed(&self, id: u32, uses: &[Vec<u32>], tags: &HashSet<V>) -> Option<(V, u32)> {
        let mut visit = vec![(id, 0)];
        let mut seen = HashSet::new();
        while let Some((i, h)) = visit.pop() {
            if !seen.insert((i, h)) {
                continue;
            }
            let v = V::Inst(i);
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
                            _ => return Some((v, user)),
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
                    _ => return Some((v, user)),
                }
            }
        }
        None
    }

    pub(crate) fn study_demand(&mut self) {
        if self.study_halves.is_empty() {
            return;
        }
        if std::env::var("STUDY_DEMAND").as_deref() != Ok("1") {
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
        // None of the transfer functions can propagate to an i1 branch.
        let tags: HashSet<V> = self
            .study_halves
            .iter()
            .map(|&(id, _)| V::Inst(id))
            .collect();
        let mut remove = Vec::new();
        let mut kept = 0;
        let trace = std::env::var_os("STUDY_TRACE").is_some();
        for &(id, bits) in &self.study_halves {
            if !live[id as usize] {
                continue;
            }
            assert!(matches!(self.insts[id as usize].op,Op::Select(_,_,b) if b==bits));
            if let Some((ref from, user)) = self.repair_needed(id, &uses, &tags) {
                kept += 1;
                if trace {
                    eprintln!(
                        "keep={id} from={from:?} user={user} {:?}",
                        self.insts[user as usize].op
                    );
                }
            } else {
                remove.push((id, bits))
            }
        }
        eprintln!(
            "demand tagged={} removed={} kept={kept}",
            tags.len(),
            remove.len()
        );
        if remove.is_empty() {
            return;
        }
        let zero = self.i32(0);
        for (id, native) in remove {
            self.insts[id as usize].op = Op::Bin(Bin::Or, native, zero)
        }
    }
}
