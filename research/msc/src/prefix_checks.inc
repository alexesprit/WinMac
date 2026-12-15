// Negative matcher tests. Every single edit is rolled back before it can be
// serialized. Reuse the unmodified reachability plan to isolate matcher logic.
impl Module {
    fn prefix_checks(&mut self, w: &Window, plan: &Plan, preds: &[Vec<usize>]) {
        let index = V::Inst(w.state[1]);
        let zero = w.seeds[0];
        let one = w.seeds[1];
        let get = |this: &Self, v: V| this.prefix_op(v).unwrap().clone();
        macro_rules! reject {
            ($v:expr, $op:expr, $reason:literal) => {{
                let i = id($v).unwrap() as usize;
                let op = $op;
                let saved = std::mem::replace(&mut self.insts[i].op, op);
                let why = self.prefix_window(plan, w.head, preds).err();
                self.insts[i].op = saved;
                assert_eq!(why, Some($reason));
                eprintln!("refused {} {}", plan.pos[w.head], $reason);
            }};
        }
        let Op::Bin(_, stop, cap) = get(self, w.done) else {
            unreachable!()
        };
        let Op::Cmp(_, _, upper) = get(self, stop) else {
            unreachable!()
        };
        let Op::Bin(_, _, shift) = get(self, upper) else {
            unreachable!()
        };
        let selector = *w.rows.keys().next().unwrap();
        let mut first = get(self, index);
        let Op::Phi(inc) = &mut first else {
            unreachable!()
        };
        inc[0].0 = zero;
        reject!(index, first, "induction");
        reject!(w.next[1], Op::Bin(Bin::Add, index, zero), "stride");
        reject!(w.done, Op::Bin(Bin::And, stop, cap), "done");
        reject!(cap, Op::Cmp(35, w.next[0], one), "cap");
        reject!(stop, Op::Cmp(34, w.next[1], upper), "predicate");
        reject!(upper, Op::Bin(Bin::AShr, index, shift), "bound");
        reject!(upper, Op::Bin(Bin::LShr, index, shift), "count-variant");
        reject!(selector, Op::Cmp(32, index, zero), "row-index");
        reject!(selector, Op::Cmp(33, index, zero), "selector-shape");
        reject!(w.next[2], Op::Bin(Bin::Add, index, one), "carry");
        let call = w
            .body
            .iter()
            .copied()
            .find(|&i| matches!(self.insts[i as usize].op, Op::Call(..)) && Some(i) != w.load)
            .unwrap();
        let op = V::Inst(call);
        reject!(op, Op::Store(index, one), "effect");
        let Op::Call(f, mut a) = get(self, op) else {
            unreachable!()
        };
        a[0] = zero;
        reject!(op, Op::Call(f, a), "operation");
        let mut merge = get(self, V::Inst(w.merge));
        let Op::Phi(m) = &mut merge else {
            unreachable!()
        };
        m.iter_mut().find(|(_, b)| *b == w.exit).unwrap().0 = index;
        reject!(V::Inst(w.merge), merge, "live-out");
        if let Some(i) = w.load {
            let v = V::Inst(i);
            let original = get(self, v);
            let Op::Call(f, mut args) = original.clone() else {
                unreachable!()
            };
            reject!(op, original, "second-load");
            args[4] = zero;
            reject!(v, Op::Call(f, args.clone()), "raw");
            args[4] = one;
            args[5] = one;
            reject!(v, Op::Call(f, args), "raw");
            let Op::Call(_, mut args) = get(self, v) else {
                unreachable!()
            };
            args[2] = index;
            reject!(v, Op::Call(f, args.clone()), "count-variant");
            args[1] = w.next[0];
            reject!(v, Op::Call(f, args), "annotation");
        }
        assert!(self.prefix_window(plan, w.head, preds).is_ok());
    }
}
