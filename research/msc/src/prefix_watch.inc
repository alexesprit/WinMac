// Diagnostics only. A synthetic fixture has already checked one integer store
// to a designated R32Uint view per lane. Leave its address and mask unchanged.
impl Module {
    fn observe_prefix(&mut self, work: Vec<Window>, original: &Plan, edit: bool) {
        assert_eq!(env::var("STUDY_STABLE_INPUTS").as_deref(), Ok("checked"));
        let sink = env::var("TRACE_OUTPUT_ID").unwrap().parse::<u32>().unwrap();
        let mut pick = env::var("TRACE_SITES")
            .unwrap()
            .split(',')
            .map(|s| s.parse::<u64>().unwrap())
            .collect::<BTreeSet<_>>();
        let fold = match env::var("TRACE_POLICY").unwrap().as_str() {
            "word" => false,
            "fold" => true,
            _ => panic!("unknown trace mode"),
        };
        let mut events = BTreeMap::new();
        for w in work {
            let i = original.pos[w.head];
            let exit = w.exit;
            let merge = w.merge;
            if edit {
                self.specialize_prefix(w);
            }
            if !pick.remove(&i) {
                continue;
            }
            let Op::Phi(inc) = &self.insts[merge as usize].op else {
                unreachable!()
            };
            let value = inc.iter().find(|(_, p)| *p == exit).unwrap().0;
            assert!(events.insert(exit, (i as u32, value)).is_none());
            eprintln!("observe {i} {exit} {merge} {value:?}");
        }
        assert!(pick.is_empty() && !events.is_empty());
        // Follow physical edges in the current plan. Give each join a phi,
        // including loop headers. Single predecessor blocks can reuse its word.
        let p = self.plan();
        let n = self.blocks.len();
        let mut preds = vec![Vec::new(); n];
        for (b, &term) in p.terms.iter().enumerate() {
            if !p.seen[b] {
                continue;
            }
            for &dst in successors(term).iter() {
                if !preds[dst].contains(&b) {
                    preds[dst].push(b)
                }
            }
        }
        let seed = self.i32(0x468f153e);
        let ty = self.type_of(seed);
        let mut start = vec![None; n];
        let mut finish = vec![None; n];
        assert!(preds[0].is_empty());
        start[0] = Some(seed);
        let mut todo = Vec::new();
        let mut owner = None;
        for b in 0..n {
            if !p.seen[b] {
                continue;
            }
            if self.blocks[b].body.contains(&sink) {
                assert!(owner.replace(b).is_none())
            }
            if preds[b].len() > 1 {
                start[b] = Some(self.phi(b, ty));
            }
            todo.push(b);
        }
        while !todo.is_empty() {
            let prev = todo.len();
            todo.retain(|&b| {
                let Some(mut z) = start[b].or_else(|| finish[preds[b][0]]) else {
                    return true;
                };
                if let Some((tag, v)) = events.remove(&b) {
                    z = if fold {
                        let scale = self.i32(16777619);
                        let salt = self.i32(tag);
                        let m = self.bin(b, Bin::Mul, z, scale);
                        let t = self.bin(b, Bin::Xor, m, salt);
                        self.bin(b, Bin::Xor, t, v)
                    } else {
                        v
                    };
                }
                finish[b] = Some(z);
                false
            });
            assert!(todo.len() < prev);
        }
        assert!(events.is_empty());
        for (b, from) in preds.iter().enumerate() {
            if from.len() > 1 {
                self.set_phi(
                    start[b].unwrap(),
                    from.iter().map(|&k| (finish[k].unwrap(), k)).collect(),
                );
            }
        }
        let b = owner.unwrap();
        let z = finish[b].unwrap();
        assert!(original.live[sink as usize] && p.live[sink as usize]);
        let Op::Call(f, args) = &mut self.insts[sink as usize].op else {
            unreachable!()
        };
        assert_eq!(self.funcs[*f as usize].name, "dx.op.bufferStore.i32");
        assert_eq!(args.len(), 9);
        args[4..8].fill(z);
        eprintln!("trace sink {sink} block {b} value {z:?}");
    }
}
