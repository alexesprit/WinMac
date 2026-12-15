//! Finite domains for group-relative LDS addresses in exact-size compute dispatches.
use super::super::{Bin, Module, Op, Term, TypeDef, V, pred};
use std::collections::{BTreeSet, HashMap};
use std::rc::Rc;

type Values = Rc<[u32]>;
struct Ranges<'a> {
    m: &'a Module,
    threads: [u32; 3],
    known: HashMap<V, Option<Values>>,
    budget: usize,
}
fn op(m: &Module, v: V) -> Option<&Op> {
    let V::Inst(i) = v else { return None };
    Some(&m.insts[i as usize].op)
}
fn word(m: &Module, v: V) -> bool {
    matches!(m.types[m.type_of(v).0 as usize], TypeDef::Int(32))
}
fn number(m: &Module, v: V) -> Option<u32> {
    if !word(m, v) {
        return None;
    }
    let V::Const(i) = v else { return None };
    match m.consts[i as usize].1 {
        super::Const::Int(x) => Some(x as u32),
        _ => None,
    }
}
// Each true disjunct exits the loop. Enumerate just the recurrence
// that controls this test, including the value seen in the last body.
fn counter(m: &Module, b: usize, test: V) -> Option<(V, Values)> {
    let &Op::Cmp(p, next, stop) = op(m, test)? else {
        return None;
    };
    let limit = number(m, stop)?;
    let &Op::Bin(Bin::Add, phi, amount) = op(m, next)? else {
        return None;
    };
    let inc = number(m, amount)?;
    if inc == 0 || !word(m, phi) {
        return None;
    }
    let V::Inst(i) = phi else { return None };
    if !m.blocks[b].phis.contains(&i) {
        return None;
    }
    let Op::Phi(from) = op(m, phi)? else {
        return None;
    };
    let &[(init, pre), (step, back)] = from.as_slice() else {
        return None;
    };
    if pre == b || back != b || step != next {
        return None;
    }
    let mut x = number(m, init)?;
    let mut result = Vec::new();
    for _ in 0..64 {
        result.push(x);
        x = x.checked_add(inc)?;
        if match p {
            pred::EQ => x == limit,
            pred::IUGE => x >= limit,
            pred::IUGT => x > limit,
            _ => return None,
        } {
            return Some((phi, result.into()));
        }
    }
    None
}
impl<'a> Ranges<'a> {
    fn new(m: &'a Module, threads: [u32; 3]) -> Self {
        let mut known = HashMap::new();
        for (b, block) in m.blocks.iter().enumerate() {
            let Some(Term::CondBr(cond, exit, back)) = block.term else {
                continue;
            };
            if b != back || b == exit {
                continue;
            }
            let choices = match op(m, cond) {
                Some(&Op::Bin(Bin::Or, a, z)) => [Some(a), Some(z)],
                _ => [Some(cond), None],
            };
            for v in choices.into_iter().flatten() {
                if let Some((phi, values)) = counter(m, b, v) {
                    known.insert(phi, Some(values));
                }
            }
        }
        Self {
            m,
            threads,
            known,
            budget: 1 << 20,
        }
    }
    fn values(&mut self, v: V, depth: u8) -> Option<Values> {
        if let Some(x) = self.known.get(&v) {
            return x.clone();
        }
        if depth >= 40 || !word(self.m, v) {
            return None;
        }
        self.known.insert(v, None);
        let x = self.compute(v, depth + 1);
        self.known.insert(v, x.clone());
        x
    }
    fn compute(&mut self, v: V, depth: u8) -> Option<Values> {
        if let Some(x) = number(self.m, v) {
            return Some(Rc::from([x]));
        }
        match op(self.m, v)? {
            Op::Call(f, args) if self.m.funcs[*f as usize].name == "dx.op.threadIdInGroup.i32" => {
                let &[code, axis] = args.as_slice() else {
                    return None;
                };
                if number(self.m, code) != Some(95) {
                    return None;
                }
                let n = *self.threads.get(number(self.m, axis)? as usize)?;
                Some((0..n).collect::<Vec<_>>().into())
            }
            &Op::Bin(kind, l, r) => {
                let left = self.values(l, depth)?;
                let right = self.values(r, depth)?;
                let pairs = left.len().checked_mul(right.len())?;
                if pairs > 32768 {
                    return None;
                }
                self.budget = self.budget.checked_sub(pairs)?;
                let mut result = BTreeSet::new();
                for &x in left.iter() {
                    for &y in right.iter() {
                        result.insert(match kind {
                            Bin::Add => x.wrapping_add(y),
                            Bin::Sub => x.wrapping_sub(y),
                            Bin::Mul => x.wrapping_mul(y),
                            Bin::And => x & y,
                            Bin::Or => x | y,
                            Bin::Xor => x ^ y,
                            Bin::Shl => x.checked_shl(y)?,
                            Bin::LShr => x.checked_shr(y)?,
                            _ => return None,
                        });
                        if result.len() > 4096 {
                            return None;
                        }
                    }
                }
                Some(result.into_iter().collect::<Vec<_>>().into())
            }
            _ => None,
        }
    }
}
impl Module {
    pub(crate) fn elide_lds_bounds(&mut self, threads: [u32; 3], words: u32) {
        if self.lds_bounds_checks.is_empty() {
            return;
        }
        if words == 0
            || threads.contains(&0)
            || !matches!(
                threads.iter().copied().try_fold(1u32, u32::checked_mul),
                Some(1..=1024)
            )
        {
            return;
        }
        let live = self.live();
        let mut analysis = Ranges::new(self, threads);
        let mut proved = Vec::new();
        for &test in &self.lds_bounds_checks {
            let V::Inst(id) = test else { continue };
            if !live[id as usize] {
                continue;
            }
            let Some(&Op::Cmp(pred::IULT, index, limit)) = op(self, test) else {
                continue;
            };
            if number(self, limit) == Some(words)
                && analysis
                    .values(index, 0)
                    .is_some_and(|set| !set.is_empty() && set.iter().all(|&value| value < words))
            {
                proved.push(id);
            }
        }
        if proved.is_empty() {
            return;
        }
        let literal = self.bool(true);
        let mut subst = vec![None; self.insts.len()];
        for id in proved {
            subst[id as usize] = Some(literal);
        }
        let replace = |v: V| match v {
            V::Inst(i) => subst[i as usize].unwrap_or(v),
            _ => v,
        };
        for inst in &mut self.insts {
            super::map_operands(&mut inst.op, replace)
        }
        for block in &mut self.blocks {
            if let Some(Term::CondBr(ref mut cond, ..)) = block.term {
                *cond = replace(*cond)
            }
        }
    }
}

#[test]
fn lds_proof_uses_axis_extent_and_preserves_dynamic_and_wrapped_addresses() {
    use super::super::Attr;
    for (threads, expected) in [([8, 8, 1], true), ([4, 16, 1], false)] {
        let mut m = Module::default();
        let head = m.new_block();
        let yes = m.new_block();
        let no = m.new_block();
        let i32t = m.int(32);
        let ty = m.func_ty(i32t, vec![i32t, i32t]);
        let tid = m.function("dx.op.threadIdInGroup.i32", ty, Some(Attr::ReadNone), false);
        let opcode = m.i32(95);
        let y = m.i32(1);
        let id = m.call(head, tid, vec![opcode, y]);
        let words = m.i32(8);
        let inside = m.cmp(head, pred::IULT, id, words);
        m.lds_bounds_checks.push(inside);
        m.terminate(head, Term::CondBr(inside, yes, no));

        let wrapped = m.i32(u32::MAX);
        let wrapped = m.bin(yes, Bin::Add, id, wrapped);
        let outside = m.cmp(yes, pred::IULT, wrapped, words);
        m.lds_bounds_checks.push(outside);
        let dynamic = m.global("dynamic", i32t, 3);
        let index = m.load(yes, dynamic);
        let unknown = m.cmp(yes, pred::IULT, index, words);
        m.lds_bounds_checks.push(unknown);
        let both = m.bin(yes, Bin::Or, outside, unknown);
        m.terminate(yes, Term::CondBr(both, no, no));
        m.terminate(no, Term::Ret);

        m.elide_lds_bounds(threads, 8);

        let Some(Term::CondBr(result, ..)) = m.blocks[head].term else {
            unreachable!()
        };
        assert_eq!(m.int_value(result).is_some(), expected);
        let Some(&Op::Bin(Bin::Or, a, b)) = op(&m, both) else {
            unreachable!()
        };
        assert_eq!((a, b), (outside, unknown));
    }
}
