//! The nested case requires an additional certificate in the original union
//! traversal. All owners of one bit must compute the same broadcast inputs.
use super::*;

impl Graph<'_> {
    fn word_index(&self, entry: BlockId, exit: BlockId) -> Option<V> {
        let Term::CondBr(cond, yes, no) = self.term(exit)? else {
            return None;
        };
        let &Op::Bin(logic, bound, watchdog) = self.op(cond)? else {
            return None;
        };
        let (next, head, word_pred, watchdog_pred) = match logic {
            Bin::Or => (yes, no, pred::EQ, pred::IUGE),
            Bin::And => (no, yes, pred::NE, pred::IULT),
            _ => return None,
        };
        require!(
            next != head
                && self.at(cond) == Some(exit)
                && self.preds[head].len() == 2
                && self.preds[head].contains(&exit)
        );
        let seed = *self.preds[head].iter().find(|&&b| b != exit)?;
        require!(
            matches!(self.term(seed), Some(Term::Br(b)) if b == head)
                && self.code[seed].iter().all(|&id| matches!(
                    self.node(id),
                    Op::Cast(..) | Op::Bin(..) | Op::Cmp(..) | Op::Select(..)
                ))
        );
        let induction = |test, pred, limit| {
            let &Op::Cmp(kind, step, stop) = self.op(test)? else {
                return None;
            };
            require!(
                kind == pred
                    && self.int(stop, 32, limit)
                    && self.at(test) == Some(exit)
                    && self.at(step) == Some(exit)
            );
            let value = self.increment(step)?;
            require!(self.at(value) == Some(head));
            let phi = self.phi(self.id(value)?)?;
            require!(
                phi.len() == 2
                    && phi.get(&exit) == Some(&step)
                    && phi.get(&seed).is_some_and(|&v| self.int(v, 32, 0))
            );
            Some(value)
        };
        let word = induction(bound, word_pred, 8)?;
        let cap = induction(watchdog, watchdog_pred, 16384)?;
        require!(
            word != cap
                && self.code[exit]
                    .iter()
                    .filter(|&&id| !matches!(self.node(id), Op::Phi(_)))
                    .count()
                    == 5
        );

        // All paths through this single-entry prefix must lead to the bit
        // loop entry, without cycling or bypassing to the word exit.
        let mut seen = BTreeSet::new();
        let mut pending = vec![head];
        while let Some(b) = pending.pop() {
            if !seen.insert(b) {
                continue;
            }
            require!(b != exit && b != seed && b != next);
            if b != entry {
                let successors: Vec<_> = self.successors(b).collect();
                require!(!successors.is_empty() && !successors.contains(&head));
                pending.extend(successors);
            }
        }
        require!(
            seen.contains(&entry)
                && seen
                    .iter()
                    .all(|&b| b == head || self.preds[b].is_subset(&seen))
        );
        let mut ready = vec![head];
        let mut visited = BTreeSet::new();
        while let Some(b) = ready.pop() {
            if !visited.insert(b) {
                continue;
            }
            if b != entry {
                ready.extend(
                    self.successors(b)
                        .filter(|&s| self.preds[s].is_subset(&visited)),
                );
            }
        }
        require!(visited == seen);

        let mut pending = vec![next];
        let mut visited = BTreeSet::new();
        while let Some(b) = pending.pop() {
            if visited.insert(b) {
                require!(!seen.contains(&b));
                pending.extend(self.successors(b));
            }
        }
        Some(word)
    }

    pub(super) fn prove_nested(
        &self,
        entry: BlockId,
        front: BlockId,
        exit: BlockId,
        bit: V,
        core: &BTreeSet<BlockId>,
        first_reads: &[(InstId, V)],
    ) -> Option<()> {
        require!(!first_reads.is_empty());
        let word = self.word_index(entry, exit)?;
        let mut handles = BTreeSet::new();
        for &(_, operand) in first_reads {
            let mut pending = vec![operand];
            let mut seen = BTreeSet::new();
            while let Some(v) = pending.pop() {
                if !seen.insert(v) || v == word || v == bit {
                    continue;
                }
                if let V::Const(i) = v {
                    require!(matches!(
                        self.m.consts[i as usize].1,
                        Const::Int(_) | Const::Float(_)
                    ));
                    continue;
                }
                let at = self.at(v)?;
                require!(core.contains(&at) || at == front);
                match self.op(v)? {
                    &Op::Select(c, a, b) => pending.extend([c, a, b]),
                    &Op::Cast(Cast::Bitcast, a) => pending.push(a),
                    &Op::Cmp(pred::EQ, a, b)
                    | &Op::Bin(
                        Bin::Add | Bin::Sub | Bin::Mul | Bin::And | Bin::Or | Bin::Shl | Bin::LShr,
                        a,
                        b,
                    ) => pending.extend([a, b]),
                    Op::Call(f, args) if self.pure_call(&self.m.funcs[*f as usize].name, args) => {
                        pending.extend(args.iter().skip(1).copied())
                    }
                    &Op::Extract(load, 0) => {
                        require!(
                            self.at(load).is_some_and(|b| core.contains(&b))
                                && matches!(self.ty(load), TypeDef::Struct(Some(name), _) if name == "dx.types.ResRet.f32")
                        );
                        let (handle, offset, mask) = self.byte_read(load)?;
                        require!(self.int(mask, 8, 1) && self.ty(offset) == &TypeDef::Int(32));
                        handles.insert(handle);
                        pending.push(offset);
                    }
                    _ => return None,
                }
            }
            require!(seen.contains(&word) && seen.contains(&bit));
        }
        require!(handles.len() == 1);
        Some(())
    }
}
