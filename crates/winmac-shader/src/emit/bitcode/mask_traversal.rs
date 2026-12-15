//! Lane-local traversal of an owned bit set in a single SIMD32 group.
//!
//! The certificate matches the live graph and folded edges used by the
//! serializer. The caller must supply valid, stable nonaliasing input views
//! and guarantee entry convergence and any required downstream reconvergence.
use super::*;
use std::collections::{BTreeMap, BTreeSet};

type BlockId = usize;
type InstId = u32;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Use {
    Inst(InstId),
    Branch(BlockId),
}

struct Graph<'a> {
    m: &'a Module,
    plan: Plan,
    code: Vec<Vec<InstId>>,
    at: Vec<Option<BlockId>>,
    uses: Vec<BTreeSet<Use>>,
    preds: Vec<BTreeSet<BlockId>>,
}

macro_rules! require {
    ($condition:expr) => {
        if !$condition {
            return None;
        }
    };
}

mod nested;
#[cfg(test)]
mod tests;

#[derive(Debug)]
struct Traversal {
    // Replace the two reductions with the lane's mask and the first-lane
    // broadcast of the loop phi with the lane's own remaining state.
    edits: Vec<(InstId, V)>,
}

impl<'a> Graph<'a> {
    fn new(m: &'a Module) -> Self {
        let plan = m.plan();
        let mut code = vec![Vec::new(); m.blocks.len()];
        let mut preds = vec![BTreeSet::new(); m.blocks.len()];
        let mut at = vec![None; m.insts.len()];
        let mut uses = vec![BTreeSet::new(); m.insts.len()];
        let mut record = |v, user| {
            if let V::Inst(id) = v {
                uses[id as usize].insert(user);
            }
        };
        for &b in &plan.layout {
            let block = &m.blocks[b];
            for &id in block.phis.iter().chain(&block.body) {
                if !plan.live[id as usize] {
                    continue;
                }
                code[b].push(id);
                at[id as usize] = Some(b);
                let op = &m.insts[id as usize].op;
                if let Op::Phi(incoming) = op {
                    for &(v, from) in incoming {
                        if plan.edge_fast(from, b) {
                            record(v, Use::Inst(id));
                        }
                    }
                } else {
                    for_each_operand(op, |v| record(v, Use::Inst(id)));
                }
            }
            if let Some(Term::CondBr(cond, ..)) = plan.terms[b] {
                record(cond, Use::Branch(b));
            }
            for next in plan.succ_to[b].into_iter().filter(|&n| n != u32::MAX) {
                preds[next as usize].insert(b);
            }
        }
        Self {
            m,
            plan,
            code,
            at,
            uses,
            preds,
        }
    }

    fn id(&self, v: V) -> Option<InstId> {
        let V::Inst(id) = v else { return None };
        self.at[id as usize].map(|_| id)
    }

    fn at(&self, v: V) -> Option<BlockId> {
        self.at[self.id(v)? as usize]
    }

    fn op(&self, v: V) -> Option<&Op> {
        Some(&self.m.insts[self.id(v)? as usize].op)
    }

    fn node(&self, id: InstId) -> &Op {
        &self.m.insts[id as usize].op
    }

    fn ty(&self, v: V) -> &TypeDef {
        &self.m.types[self.m.type_of(v).0 as usize]
    }

    fn int(&self, v: V, width: u32, value: i64) -> bool {
        self.ty(v) == &TypeDef::Int(width) && self.m.int_value(v) == Some(value)
    }

    fn cmp(&self, v: V, kind: u8, left: V, right: V) -> bool {
        matches!(self.op(v), Some(&Op::Cmp(p, a, b)) if (p, a, b) == (kind, left, right))
    }

    fn intrinsic(&self, v: V) -> Option<(&str, &[V])> {
        let Op::Call(f, args) = self.op(v)? else {
            return None;
        };
        Some((&self.m.funcs[*f as usize].name, args))
    }

    fn intrinsic_args(&self, v: V, name: &str) -> Option<&[V]> {
        let (got, args) = self.intrinsic(v)?;
        (got == name).then_some(args)
    }

    fn phi(&self, id: InstId) -> Option<BTreeMap<BlockId, V>> {
        let Op::Phi(incoming) = self.node(id) else {
            return None;
        };
        let b = self.at[id as usize]?;
        let mut values = BTreeMap::new();
        for &(v, pred) in incoming {
            if self.plan.edge_fast(pred, b) && values.insert(self.plan.src(pred), v).is_some() {
                return None;
            }
        }
        Some(values)
    }

    fn term(&self, b: BlockId) -> Option<Term> {
        Some(match self.plan.terms[b]? {
            Term::Br(t) => Term::Br(self.plan.to(t)),
            Term::CondBr(c, t, f) => Term::CondBr(c, self.plan.to(t), self.plan.to(f)),
            Term::Ret => Term::Ret,
        })
    }

    fn successors(&self, b: BlockId) -> impl Iterator<Item = BlockId> {
        self.plan.succ_to[b]
            .into_iter()
            .filter(|&p| p != u32::MAX)
            .map(|p| p as usize)
    }

    fn used_by(&self, v: V, expected: &[Use]) -> bool {
        self.id(v).is_some_and(|id| {
            self.uses[id as usize]
                .iter()
                .copied()
                .eq(BTreeSet::from_iter(expected.iter().copied()))
        })
    }

    fn use_block(&self, user: Use) -> BlockId {
        match user {
            Use::Branch(b) => b,
            Use::Inst(id) => self.at[id as usize].expect("indexed live user"),
        }
    }

    fn or_input(&self, id: InstId) -> Option<V> {
        let v = V::Inst(id);
        let &[opcode, input, kind] = self.intrinsic_args(v, "dx.op.waveActiveBit.i32")? else {
            return None;
        };
        require!(
            self.ty(v) == &TypeDef::Int(32)
                && self.int(opcode, 32, 120)
                && self.m.int_value(kind) == Some(1)
        );
        Some(input)
    }

    fn annotated_handle(&self, v: V, kind: i64) -> Option<(V, i64)> {
        let &[opcode, handle, V::Const(properties)] =
            self.intrinsic_args(v, "dx.op.annotateHandle")?
        else {
            return None;
        };
        let Const::Aggregate(parts) = &self.m.consts[properties as usize].1 else {
            return None;
        };
        let &[tag, extra] = parts.as_slice() else {
            return None;
        };
        require!(self.int(opcode, 32, 216) && self.int(V::Const(tag), 32, kind));
        Some((handle, self.m.int_value(V::Const(extra))?))
    }

    /// Entry-fixed read-only raw view. Its index can depend only on uniform
    /// root constants and the listed scalar operations.
    fn fixed_raw_view(&self, v: V) -> Option<()> {
        let entry = self.plan.layout[0];
        require!(self.at(v) == Some(entry));
        let (handle, properties) = self.annotated_handle(v, 11)?;
        require!(properties == 0);
        let &[opcode, index, sampler, divergent] =
            self.intrinsic_args(handle, "dx.op.createHandleFromHeap")?
        else {
            return None;
        };
        require!(self.int(opcode, 32, 218) && self.int(sampler, 1, 0) && self.int(divergent, 1, 0));
        let mut pending = vec![index];
        let mut seen = BTreeSet::new();
        while let Some(v) = pending.pop() {
            if !seen.insert(v) {
                continue;
            }
            if self.m.int_value(v).is_some() {
                continue;
            }
            require!(self.at(v) == Some(entry));
            match *self.op(v)? {
                Op::Extract(load, _) => {
                    let &[opcode, cbuffer, slot] =
                        self.intrinsic_args(load, "dx.op.cbufferLoadLegacy.i32")?
                    else {
                        return None;
                    };
                    let (base, _) = self.annotated_handle(cbuffer, 13)?;
                    let &[bind, _, index, nonuniform] =
                        self.intrinsic_args(base, "dx.op.createHandleFromBinding")?
                    else {
                        return None;
                    };
                    require!(
                        self.int(opcode, 32, 59)
                            && self.int(bind, 32, 217)
                            && self.int(index, 32, 0)
                            && self.int(nonuniform, 1, 0)
                            && self.m.int_value(slot).is_some()
                    );
                }
                Op::Bin(Bin::Add | Bin::LShr | Bin::Shl | Bin::And | Bin::Mul, a, b)
                | Op::Cmp(pred::IUGT, a, b) => pending.extend([a, b]),
                Op::Select(c, a, b) => pending.extend([c, a, b]),
                _ => return None,
            }
        }
        Some(())
    }

    fn byte_read(&self, v: V) -> Option<(V, V, V)> {
        let &[opcode, handle, offset, V::Const(field), mask, align] =
            self.intrinsic_args(v, "dx.op.rawBufferLoad.f32")?
        else {
            return None;
        };
        require!(
            self.int(opcode, 32, 139)
                && self.int(align, 32, 4)
                && matches!(self.m.consts[field as usize].1, Const::Undef)
                && matches!(self.m.int_value(mask), Some(1 | 3 | 7 | 15))
        );
        Some((handle, offset, mask))
    }

    fn pure_call(&self, name: &str, args: &[V]) -> bool {
        let Some(&opcode) = args.first() else {
            return false;
        };
        matches!(
            (name, self.m.int_value(opcode)),
            ("dx.op.legacyF16ToF32", Some(131))
                | ("dx.op.binary.f32", Some(35 | 36))
                | ("dx.op.tertiary.f32", Some(46))
                | ("dx.op.unary.f32", Some(6 | 7 | 24 | 25))
        )
    }

    fn increment(&self, v: V) -> Option<V> {
        let &Op::Bin(Bin::Add, counter, one) = self.op(v)? else {
            return None;
        };
        require!(self.ty(v) == &TypeDef::Int(32) && self.int(one, 32, 1));
        Some(counter)
    }

    fn bounded_body_loop(&self, b: BlockId) -> Option<()> {
        let Term::CondBr(cond, yes, no) = self.term(b)? else {
            return None;
        };
        let (logic, pred) = match (yes == b, no == b) {
            (false, true) => (Bin::Or, pred::IUGE),
            (true, false) => (Bin::And, pred::IULT),
            _ => return None,
        };
        let &Op::Bin(op, a, z) = self.op(cond)? else {
            return None;
        };
        require!(op == logic && self.at(cond) == Some(b));
        [a, z].into_iter().find_map(|cap| {
            let &Op::Cmp(kind, step, limit) = self.op(cap)? else {
                return None;
            };
            require!(kind == pred && self.int(limit, 32, 16384));
            let counter = self.increment(step)?;
            require!(
                [counter, step, cap]
                    .into_iter()
                    .all(|v| self.at(v) == Some(b))
            );
            let phi = self.phi(self.id(counter)?)?;
            require!(
                phi.len() == 2
                    && phi.get(&b) == Some(&step)
                    && phi.keys().copied().eq(self.preds[b].iter().copied())
                    && phi.iter().all(|(&p, &v)| p == b || self.int(v, 32, 0))
            );
            Some(())
        })
    }

    fn inspect_body(
        &self,
        start: BlockId,
        join: BlockId,
        parent: BlockId,
        nested: bool,
    ) -> Option<(BTreeSet<BlockId>, Vec<(InstId, V)>)> {
        let mut core = BTreeSet::new();
        let mut pending = vec![start];
        let mut first_reads = Vec::new();
        let mut checked_views = BTreeSet::new();
        while let Some(b) = pending.pop() {
            if b == join || !core.insert(b) {
                continue;
            }
            let edges: BTreeSet<_> = self.successors(b).collect();
            require!(!edges.is_empty() && !edges.contains(&parent));
            if edges.contains(&b) {
                self.bounded_body_loop(b)?;
            }
            pending.extend(edges.into_iter().filter(|&p| p != b));
            for &id in &self.code[b] {
                let v = V::Inst(id);
                match self.node(id) {
                    Op::Select(..)
                    | Op::Phi(_)
                    | Op::Extract(..)
                    | Op::Cmp(..)
                    | Op::Cast(Cast::Bitcast | Cast::UiToFp | Cast::SiToFp, _)
                    | Op::Bin(
                        Bin::Add
                        | Bin::Sub
                        | Bin::Mul
                        | Bin::And
                        | Bin::Or
                        | Bin::Xor
                        | Bin::Shl
                        | Bin::LShr,
                        ..,
                    ) => {}
                    Op::Bin(Bin::SDiv, ..) if self.ty(v) == &TypeDef::Float => {}
                    Op::Call(f, args) => {
                        let name = self.m.funcs[*f as usize].name.as_str();
                        if self.pure_call(name, args) {
                            continue;
                        }
                        if nested && name == "dx.op.waveReadLaneFirst.i32" {
                            let &[opcode, operand] = args.as_slice() else {
                                return None;
                            };
                            require!(
                                self.int(opcode, 32, 118)
                                    && self.ty(v) == &TypeDef::Int(32)
                                    && self.ty(operand) == &TypeDef::Int(32)
                                    && self.id(operand).is_some()
                            );
                            first_reads.push((id, operand));
                            continue;
                        }
                        let (handle, ..) = self.byte_read(v)?;
                        if checked_views.insert(handle) {
                            self.fixed_raw_view(handle)?;
                        }
                    }
                    _ => return None,
                }
            }
        }
        require!(
            self.preds[start] == BTreeSet::from([parent])
                && core
                    .iter()
                    .all(|&b| b == start || self.preds[b].is_subset(&core))
        );
        // Topological order after the independently bounded self-loops.
        let mut degrees: BTreeMap<_, _> = core
            .iter()
            .map(|&b| {
                (
                    b,
                    self.preds[b]
                        .iter()
                        .filter(|&&p| p != b && p != parent)
                        .count(),
                )
            })
            .collect();
        let mut ready = vec![start];
        let mut covered = BTreeSet::new();
        while let Some(b) = ready.pop() {
            require!(covered.insert(b));
            for e in self
                .successors(b)
                .filter(|&e| e != b && e != join)
                .collect::<BTreeSet<_>>()
            {
                let degree = degrees.get_mut(&e)?;
                *degree = degree.checked_sub(1)?;
                if *degree == 0 {
                    ready.push(e);
                }
            }
        }
        require!(covered == core);
        Some((core, first_reads))
    }

    fn certify(&self, reduction: InstId, nested: bool) -> Option<Traversal> {
        use Use::{Branch, Inst as User};
        let red = V::Inst(reduction);
        let entry = self.at(red)?;
        let [.., a, duplicate, b, r, test] = self.code[entry].as_slice() else {
            return None;
        };
        require!(*r == reduction && self.uses[*duplicate as usize].is_empty());
        let (a, b, test) = (V::Inst(*a), V::Inst(*b), V::Inst(*test));
        require!(self.or_input(*duplicate)? == a && self.or_input(reduction)? == b);
        let &Op::Select(active, own, zero) = self.op(b)? else {
            return None;
        };
        require!(
            matches!(self.op(a), Some(&Op::Select(c, x, z)) if (c,x,z) == (active,own,zero))
                && self.ty(a) == &TypeDef::Int(32)
                && self.ty(b) == &TypeDef::Int(32)
                && self.int(active, 1, -1)
                && self.int(zero, 32, 0)
        );
        self.id(own)?;
        let Term::CondBr(check, empty, front) = self.term(entry)? else {
            return None;
        };
        require!(
            check == test
                && self.cmp(test, pred::EQ, red, zero)
                && self.used_by(test, &[Branch(entry)])
                && empty != front
                && self.code[empty].is_empty()
                && self.preds[front] == BTreeSet::from([entry])
                && self.preds[empty] == self.preds[front]
        );
        for &id in &self.code[front] {
            require!(
                self.ty(V::Inst(id)) == &TypeDef::Int(32)
                    && matches!(
                        self.node(id),
                        Op::Bin(
                            Bin::And | Bin::Add | Bin::Mul | Bin::Shl | Bin::LShr | Bin::Or,
                            ..
                        )
                    )
            );
        }
        let Term::Br(head) = self.term(front)? else {
            return None;
        };
        let Term::Br(exit) = self.term(empty)? else {
            return None;
        };
        require!(self.preds[head].len() == 2 && self.preds[head].contains(&front));
        let back = *self.preds[head].iter().find(|&&b| b != front)?;
        let header = &self.code[head];
        require!((10..=17).contains(&header.len()));
        let (state, tail) = header.split_at(header.len() - 7);
        require!(state.iter().all(
            |&v| matches!(self.node(v), Op::Phi(_)) && self.ty(V::Inst(v)) == &TypeDef::Int(32)
        ));
        let (&counter, remaining) = state.split_first()?;
        let (&phi, payload) = remaining.split_last()?;
        let &[bc, low, lo1, lo2, bit, membership, ok] = tail else {
            return None;
        };
        let (bc, low, lo1, lo2, bit, membership, ok) = (
            V::Inst(bc),
            V::Inst(low),
            V::Inst(lo1),
            V::Inst(lo2),
            V::Inst(bit),
            V::Inst(membership),
            V::Inst(ok),
        );
        require!(self.used_by(red, &[User(self.id(test)?), User(phi)]));
        let &[opcode, source] = self.intrinsic_args(bc, "dx.op.waveReadLaneFirst.i32")? else {
            return None;
        };
        require!(
            self.ty(bc) == &TypeDef::Int(32) && self.int(opcode, 32, 118) && source == V::Inst(phi)
        );
        let &[opcode, source] = self.intrinsic_args(low, "dx.op.unaryBits.i32")? else {
            return None;
        };
        require!(self.ty(low) == &TypeDef::Int(32) && self.int(opcode, 32, 32) && source == bc);
        for (v, prev) in [(lo1, low), (lo2, lo1)] {
            require!(matches!(self.op(v), Some(&Op::Bin(Bin::And, a, mask))
                if a == prev && self.int(mask, 32, 31)));
        }
        require!(
            matches!(self.op(bit), Some(&Op::Bin(Bin::Shl, one, idx)) if self.int(one,32,1) && idx==lo2)
        );
        require!(matches!(self.op(membership), Some(&Op::Bin(Bin::And, a, b))
            if (a,b)==(bit,own) || (a,b)==(own,bit)));
        let Term::CondBr(check, start, skip) = self.term(head)? else {
            return None;
        };
        require!(
            check == ok
                && self.cmp(ok, pred::NE, zero, membership)
                && self.code[skip].is_empty()
                && self.preds[skip] == BTreeSet::from([head])
        );
        let Term::Br(join) = self.term(skip)? else {
            return None;
        };
        require!(self.preds[join].len() == 2);
        let combined = back == join;
        let values = &self.code[join];
        require!(values.len() == payload.len() + if combined { 5 } else { 2 });
        let (values, latch) = values.split_at(payload.len());
        let (cleared, last) = (V::Inst(latch[0]), V::Inst(latch[1]));
        let Term::CondBr(done, leave, more) = self.term(join)? else {
            return None;
        };
        let (inc, cap, last_use, cap_use);
        if combined {
            (inc, cap) = (V::Inst(latch[2]), V::Inst(latch[3]));
            require!(
                done == V::Inst(latch[4])
                    && more == head
                    && self.used_by(done, &[Branch(join)])
                    && matches!(self.op(done), Some(&Op::Bin(Bin::Or,a,b)) if (a,b)==(last,cap))
                    && matches!(self.op(cap), Some(&Op::Cmp(pred::IUGE, a, limit)) if a==inc && self.int(limit,32,16384))
            );
            last_use = User(latch[4]);
            cap_use = last_use;
        } else {
            let &[step, limit] = self.code[back].as_slice() else {
                return None;
            };
            (inc, cap) = (V::Inst(step), V::Inst(limit));
            let Term::CondBr(check, next, escape) = self.term(back)? else {
                return None;
            };
            require!(
                done == last
                    && more == back
                    && self.preds[back] == BTreeSet::from([join])
                    && check == cap
                    && next == head
                    && matches!(self.term(escape), Some(Term::Ret))
                    && matches!(self.op(cap), Some(&Op::Cmp(pred::IULT,a,n)) if a==inc && self.int(n,32,16384))
            );
            last_use = Branch(join);
            cap_use = Branch(back);
        }
        require!(
            matches!(self.op(cleared), Some(&Op::Bin(Bin::Xor, a, b))
            if (a,b)==(bc,bit) || (a,b)==(bit,bc))
                && self.cmp(last, pred::EQ, bc, bit)
        );
        require!(
            self.phi(phi)? == BTreeMap::from([(front, red), (back, cleared)])
                && self.used_by(
                    bc,
                    &[
                        User(self.id(low)?),
                        User(self.id(cleared)?),
                        User(self.id(last)?)
                    ]
                )
                && self.used_by(V::Inst(phi), &[User(self.id(bc)?)])
        );
        require!(
            self.code[leave].is_empty()
                && self.preds[leave] == BTreeSet::from([join])
                && matches!(self.term(leave), Some(Term::Br(b)) if b==exit)
                && self.preds[exit] == BTreeSet::from([leave, empty])
        );
        require!(
            self.increment(inc)? == V::Inst(counter)
                && self.phi(counter)? == BTreeMap::from([(front, zero), (back, inc)])
        );
        for (v, users) in [
            (V::Inst(counter), &[User(self.id(inc)?)][..]),
            (inc, &[User(counter), User(self.id(cap)?)][..]),
            (cleared, &[User(phi)][..]),
            (last, &[last_use][..]),
            (cap, &[cap_use][..]),
            (
                bit,
                &[
                    User(self.id(membership)?),
                    User(self.id(cleared)?),
                    User(self.id(last)?),
                ][..],
            ),
            (membership, &[User(self.id(ok)?)][..]),
        ] {
            require!(self.used_by(v, users));
        }
        let outputs: Vec<_> = self.code[exit]
            .iter()
            .copied()
            .filter(|&v| matches!(self.node(v), Op::Phi(_)))
            .collect();
        require!(outputs.len() == values.len());
        for &id in payload {
            let seed = self.phi(id)?;
            let &V::Inst(next) = seed.get(&back)? else {
                return None;
            };
            require!(values.contains(&next));
            let commit = self.phi(next)?;
            require!(
                commit.get(&skip) == Some(&V::Inst(id))
                    && commit.keys().copied().eq(self.preds[join].iter().copied())
            );
            let expected = BTreeMap::from([(empty, *seed.get(&front)?), (leave, V::Inst(next))]);
            let mut ends = outputs
                .iter()
                .copied()
                .filter(|&v| self.phi(v).as_ref() == Some(&expected));
            let out = ends.next()?;
            require!(ends.next().is_none() && self.used_by(V::Inst(next), &[User(id), User(out)]));
        }
        let (core, first_reads) = self.inspect_body(start, join, head, nested)?;
        require!(
            self.uses[self.id(ok)? as usize]
                .iter()
                .all(|&u| u == Branch(head) || core.contains(&self.use_block(u)))
        );
        require!(self.code[front].iter().all(|&id| {
            self.uses[id as usize]
                .iter()
                .all(|&u| self.use_block(u) == front || core.contains(&self.use_block(u)))
        }));
        require!(core.intersection(&self.preds[join]).count() == 1);
        for b in core.iter().copied().chain([head]) {
            for &id in &self.code[b] {
                if id != counter {
                    require!(self.uses[id as usize].iter().all(|&u| {
                        let at = self.use_block(u);
                        at == head || at == join || core.contains(&at)
                    }));
                }
            }
        }
        if nested {
            self.prove_nested(entry, front, exit, low, &core, &first_reads)?;
        }
        // Certify all nested reads before returning any edits to the caller.
        let mut edits = vec![
            (*duplicate, own),
            (reduction, own),
            (self.id(bc)?, V::Inst(phi)),
        ];
        edits.extend(first_reads);
        Some(Traversal { edits })
    }
}

impl Module {
    pub(crate) fn apply_mask_traversal(&mut self, local: bool, nested: bool) {
        let graph = Graph::new(self);
        let candidates = graph
            .plan
            .layout
            .iter()
            .flat_map(|&b| graph.code[b].iter().copied());
        let mut changes = BTreeMap::new();
        for id in candidates {
            if graph.uses[id as usize].is_empty() || graph.or_input(id).is_none() {
                continue;
            }
            let certified = if local {
                graph.certify(id, false)
            } else {
                None
            }
            .or_else(|| {
                if nested {
                    graph.certify(id, true)
                } else {
                    None
                }
            });
            if let Some(certified) = certified {
                for (id, value) in certified.edits {
                    if changes.insert(id, value).is_some() {
                        return;
                    }
                }
            }
        }
        if !changes.is_empty() {
            let zero = self.i32(0);
            for (id, value) in changes {
                self.insts[id as usize].op = Op::Bin(Bin::Or, value, zero);
            }
        }
    }
}
