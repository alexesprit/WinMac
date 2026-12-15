// Installed only in a separate matcher test binary. Each change affects a single
// definition, and is rolled back before serialization. Never execute a mutant.
impl Module {
    fn view_shape_checks(&mut self, ud_bytes: u32, plan: &Plan, sites: &[Decision]) {
        let get = |m: &Self, v: V| Inspect(m, ud_bytes).op(v).unwrap().clone();
        let call = |m: &Self, v: V| match get(m, v) {
            Op::Call(f, a) => (f, a),
            _ => panic!("expected call"),
        };
        let mut checked = 0;
        let mut joins = 0;
        for site in sites {
            let b = site.block;
            assert!(Inspect(self, ud_bytes).branch(plan, b).is_some());
            macro_rules! reject {
                ($v:expr, $mutation:expr, $what:literal) => {{
                    let V::Inst(i) = $v else {
                        panic!("expected instruction")
                    };
                    let replacement = $mutation;
                    let original = std::mem::replace(&mut self.insts[i as usize].op, replacement);
                    let accepted = Inspect(self, ud_bytes).branch(plan, b).is_some();
                    self.insts[i as usize].op = original;
                    assert!(!accepted, "unexpected acceptance: {}", $what);
                    checked += 1;
                }};
            }
            let Some(Term::CondBr(test, y, n)) = self.blocks[b].term else {
                unreachable!()
            };
            self.terminate(b, Term::CondBr(test, n, y));
            let accepted = Inspect(self, ud_bytes).branch(plan, b).is_some();
            self.terminate(b, Term::CondBr(test, y, n));
            assert!(!accepted);
            checked += 1;
            let Op::Cmp(_, and, zero) = get(self, test) else {
                unreachable!()
            };
            let Op::Bin(_, word, bit) = get(self, and) else {
                unreachable!()
            };
            let Op::Cast(_, extract) = get(self, word) else {
                unreachable!()
            };
            let Op::Extract(load, _) = get(self, extract) else {
                unreachable!()
            };
            let (fun, args) = call(self, load);
            let (srv, addr) = (args[1], args[2]);
            let Op::Bin(_, ix, scale) = get(self, addr) else {
                unreachable!()
            };
            let Op::Select(c, limit, raw) = get(self, ix) else {
                unreachable!()
            };
            reject!(test, Op::Cmp(32, and, zero), "reversed comparison");
            reject!(and, Op::Bin(Bin::And, word, scale), "different flag bit");
            reject!(extract, Op::Extract(load, 1), "second component");
            for &idx in &[0, 3, 4, 5] {
                let mut edited = args.clone();
                edited[idx] = zero;
                reject!(load, Op::Call(fun, edited), "raw access shape");
            }
            let (a, ann) = call(self, srv);
            let mut a2 = ann.clone();
            a2[2] = zero;
            reject!(srv, Op::Call(a, a2), "missing annotation");
            let (source, mut binding) = call(self, ann[1]);
            binding[2] = zero;
            reject!(ann[1], Op::Call(source, binding), "different table index");
            reject!(addr, Op::Bin(Bin::Mul, ix, bit), "wrong step");
            reject!(ix, Op::Select(c, raw, limit), "selection polarity");
            reject!(c, Op::Cmp(pred::IUGT, raw, zero), "wrong clamp");
            let shift = if let Op::Phi(mut incoming) = get(self, raw) {
                let v = incoming[0].0;
                incoming[0].0 = raw;
                reject!(raw, Op::Phi(incoming.clone()), "recursive join");
                // Same shifted shape, different root or byte bias.
                let other = sites
                    .iter()
                    .find(|q| q.op.binding != site.op.binding)
                    .unwrap();
                let Some(Term::CondBr(t, ..)) = self.blocks[other.block].term else {
                    unreachable!()
                };
                let Op::Cmp(_, a, _) = get(self, t) else {
                    unreachable!()
                };
                let Op::Bin(_, w, _) = get(self, a) else {
                    unreachable!()
                };
                let Op::Cast(_, e) = get(self, w) else {
                    unreachable!()
                };
                let Op::Extract(l, _) = get(self, e) else {
                    unreachable!()
                };
                let Op::Bin(_, i, _) = get(self, call(self, l).1[2]) else {
                    unreachable!()
                };
                let Op::Select(_, _, r) = get(self, i) else {
                    unreachable!()
                };
                assert!(Inspect(self, ud_bytes).shifted(r).is_some());
                incoming[0].0 = r;
                reject!(raw, Op::Phi(incoming), "unequal join");
                joins += 1;
                v
            } else {
                raw
            };
            let Op::Bin(_, offset, k) = get(self, shift) else {
                unreachable!()
            };
            reject!(shift, Op::Bin(Bin::AShr, offset, k), "signed shift");
            reject!(shift, Op::Bin(Bin::LShr, offset, scale), "wrong shift");
            let base = match get(self, offset) {
                Op::Bin(Bin::Add, v, _) => v,
                _ => offset,
            };
            let Op::Extract(row, _) = get(self, base) else {
                unreachable!()
            };
            reject!(base, Op::Extract(row, 4), "invalid lane");
            let (cb, mut values) = call(self, row);
            values[1] = srv;
            reject!(row, Op::Call(cb, values), "wrong CBV");
            for d in [y, n] {
                let item = *self.blocks[plan.to(d)]
                    .body
                    .iter()
                    .find(|&&i| {
                        plan.live[i as usize] && matches!(self.insts[i as usize].op, Op::Call(..))
                    })
                    .unwrap();
                let (f, a) = call(self, V::Inst(item));
                let (fa, annotate) = call(self, a[1]);
                let (handle, mut heap) = call(self, annotate[1]);
                let mut mixed = a.clone();
                mixed[1] = srv;
                reject!(V::Inst(item), Op::Call(f, mixed), "wrong handle");
                let mut coord = a.clone();
                coord[2] = if a[2] == zero { scale } else { zero };
                reject!(V::Inst(item), Op::Call(f, coord), "different index");
                let mut props = annotate.clone();
                props[2] = zero;
                reject!(a[1], Op::Call(fa, props), "bad typed properties");
                heap[3] = args[4];
                reject!(annotate[1], Op::Call(handle, heap), "nonuniform");
            }
            assert_eq!(Inspect(self, ud_bytes).branch(plan, b).unwrap().op, site.op);
        }
        eprintln!("view mutation checks {checked} joins {joins}");
    }
}
