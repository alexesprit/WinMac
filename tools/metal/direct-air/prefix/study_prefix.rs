// Installed in the isolated compiler's bitcode::opt module only.
// Caller contract: stable, disjoint, valid SRVs throughout the dispatch.
use super::super::*;
use super::map_operands;
use std::collections::{BTreeMap, BTreeSet};
use std::env;

include!("prefix_checks.inc");

struct Window {
    head: usize,
    entry: usize,
    exit: usize,
    merge: u32,
    state: [u32; 3],
    seeds: [V; 3],
    next: [V; 3],
    done: V,
    body: Vec<u32>,
    rows: BTreeMap<V, u32>,
    load: Option<u32>,
    equality: bool,
}
type Checked<T> = Result<T, &'static str>;
macro_rules! require {
    ($e:expr, $why:expr) => {
        if !($e) {
            return Err($why);
        }
    };
}
fn id(v: V) -> Checked<u32> {
    if let V::Inst(k) = v {
        Ok(k)
    } else {
        Err("instruction")
    }
}

impl Module {
    fn prefix_op(&self, v: V) -> Checked<&Op> {
        Ok(&self.insts[id(v)? as usize].op)
    }
    fn prefix_count_read(&self, args: &[V]) -> Checked<()> {
        require!(
            args.len() == 6
                && self.int_value(args[0]) == Some(139)
                && self.int_value(args[4]) == Some(1)
                && self.int_value(args[5]) == Some(4),
            "raw"
        );
        let Op::Call(f, a) = self.prefix_op(args[1])? else {
            return Err("annotation");
        };
        require!(
            self.funcs[*f as usize].name == "dx.op.annotateHandle" && a.len() == 3,
            "annotation"
        );
        let V::Const(c) = a[2] else {
            return Err("properties");
        };
        let Const::Aggregate(p) = &self.consts[c as usize].1 else {
            return Err("properties");
        };
        require!(
            p.len() == 2
                && self.int_value(V::Const(p[0])) == Some(11)
                && self.int_value(V::Const(p[1])) == Some(0),
            "raw-srv"
        );
        let Op::Call(m, heap) = self.prefix_op(a[1])? else {
            return Err("heap");
        };
        require!(
            self.funcs[*m as usize].name == "dx.op.createHandleFromHeap"
                && heap.len() == 4
                && self.int_value(heap[2]) == Some(0)
                && self.int_value(heap[3]) == Some(0),
            "uniform-handle"
        );
        Ok(())
    }
    fn prefix_window(&self, plan: &Plan, h: usize, predecessors: &[Vec<usize>]) -> Checked<Window> {
        let block = &self.blocks[h];
        let Some(Term::CondBr(done, ex, back)) = block.term else {
            return Err("conditional");
        };
        require!(
            back == h && ex != h && predecessors[h].len() == 2 && predecessors[ex] == [h],
            "edges"
        );
        let pre = *predecessors[h].iter().find(|&&p| p != h).ok_or("entry")?;
        let empty = |b: usize| {
            self.blocks[b]
                .phis
                .iter()
                .chain(&self.blocks[b].body)
                .all(|&i| !plan.live[i as usize])
        };
        require!(
            empty(pre) && empty(ex) && matches!(self.blocks[pre].term,Some(Term::Br(b)) if b==h),
            "dedicated-entry"
        );
        let Some(Term::Br(join)) = self.blocks[ex].term else {
            return Err("dedicated-exit");
        };
        let live = |i: &&u32| plan.live[**i as usize];
        let state: [u32; 3] = block
            .phis
            .iter()
            .filter(live)
            .copied()
            .collect::<Vec<_>>()
            .try_into()
            .map_err(|_| "three-phis")?;
        let mut seeds = [done; 3];
        let mut next = seeds;
        for (i, &x) in state.iter().enumerate() {
            let inst = &self.insts[x as usize];
            require!(
                matches!(self.types[inst.ty.0 as usize], TypeDef::Int(32)),
                "phi-width"
            );
            let Op::Phi(inc) = &inst.op else {
                return Err("phi");
            };
            require!(
                inc.len() == 2 && inc[0].1 == pre && inc[1].1 == h,
                "incoming"
            );
            (seeds[i], next[i]) = (inc[0].0, inc[1].0);
            if i < 2 {
                require!(self.int_value(seeds[i]) == Some(i as i64), "induction");
                require!(
                    matches!(self.prefix_op(next[i])?,Op::Bin(Bin::Add,v,n)
                    if *v==V::Inst(x) && self.int_value(*n)==Some(1)),
                    "stride"
                );
            }
        }
        let Op::Bin(Bin::Or, stop, cap) = self.prefix_op(done)? else {
            return Err("done");
        };
        require!(
            matches!(self.prefix_op(*cap)?,Op::Cmp(35,t,n)
            if *t==next[0] && self.int_value(*n)==Some(16384)),
            "cap"
        );
        let Op::Cmp(pred, iv, limit) = self.prefix_op(*stop)? else {
            return Err("compare");
        };
        require!(*iv == next[1] && matches!(*pred, 32 | 35), "predicate");
        let equality = *pred == 32;
        let Op::Bin(Bin::LShr, count, shift) = self.prefix_op(*limit)? else {
            return Err("bound");
        };
        let shift_ok = self.int_value(*shift) == Some(24)
            || matches!(self.prefix_op(*shift)?,
            Op::Bin(Bin::And,n,m) if self.int_value(*n)==Some(24) && self.int_value(*m)==Some(31));
        require!(shift_ok, "count-byte");

        let body = block.body.iter().filter(live).copied().collect::<Vec<_>>();
        let inside = state
            .iter()
            .chain(&body)
            .map(|&i| V::Inst(i))
            .collect::<BTreeSet<_>>();
        let mut rows = BTreeMap::new();
        let mut load = None;
        require!(
            inside.contains(&next[2])
                && matches!(self.prefix_op(next[2])?, Op::Cast(Cast::Bitcast, _)),
            "carry"
        );
        let mut uses = [0_usize; 8];
        for &i in &body {
            match &self.insts[i as usize].op {
                Op::Cmp(32, idx, n) if *idx == V::Inst(state[1]) => {
                    let t = self.int_value(*n).ok_or("row-index")?;
                    require!((1..=7).contains(&t), "row-index");
                    rows.insert(V::Inst(i), t as u32);
                }
                Op::Select(c, _, _) => {
                    if let Some(&n) = rows.get(c) {
                        uses[n as usize] += 1;
                    }
                }
                Op::Call(f, args) => {
                    let op = self.int_value(*args.first().ok_or("opcode")?);
                    match (self.funcs[*f as usize].name.as_str(), op) {
                        ("dx.op.tertiary.f32", Some(46)) | ("dx.op.unary.f32", Some(7)) => (),
                        ("dx.op.rawBufferLoad.f32", Some(139)) => {
                            self.prefix_count_read(args)?;
                            require!(load.replace(i).is_none(), "second-load");
                        }
                        _ => return Err("operation"),
                    }
                }
                Op::Bin(Bin::And | Bin::Or | Bin::Add | Bin::Sub | Bin::Mul | Bin::LShr, _, _)
                | Op::Cast(Cast::Bitcast, _)
                | Op::Extract(_, _)
                | Op::Cmp(..) => (),
                _ => return Err("effect"),
            }
        }
        let first = if equality { 2 } else { 1 };
        require!(
            rows.len() == 8 - first
                && uses[first..].iter().all(|&n| n == 4)
                && uses[..first].iter().all(|&n| n == 0),
            "selector-shape"
        );

        // A count read must be the same for every iteration. No other reads
        // can be speculated. The constant bound is also independent of phis.
        let mut pending = vec![*count];
        let mut seen = BTreeSet::new();
        while let Some(x) = pending.pop() {
            if !inside.contains(&x) || !seen.insert(x) {
                continue;
            }
            let op = self.prefix_op(x)?;
            require!(!matches!(op, Op::Phi(..)), "count-variant");
            if matches!(op, Op::Call(..)) {
                require!(Some(id(x)?) == load, "count-call");
            }
            for_each_operand(op, |a| pending.push(a));
        }
        if let Some(i) = load {
            require!(seen.contains(&V::Inst(i)), "unrelated-load");
        }
        let mut outgoing = None;
        for &p in &plan.layout {
            if p == h {
                continue;
            }
            let b = &self.blocks[p];
            if let Some(Term::CondBr(k, ..)) = b.term {
                require!(!inside.contains(&k), "outside-condition");
            }
            for &i in b.phis.iter().chain(&b.body).filter(live) {
                let op = &self.insts[i as usize].op;
                let mut reads = Vec::new();
                for_each_operand(op, |x| {
                    if inside.contains(&x) {
                        reads.push(x)
                    }
                });
                if reads.is_empty() {
                    continue;
                }
                require!(
                    reads == [next[2]] && p == join && outgoing.is_none(),
                    "live-out"
                );
                require!(
                    matches!(op,Op::Phi(inc) if inc.contains(&(next[2],ex))),
                    "merge"
                );
                outgoing = Some(i);
            }
        }
        Ok(Window {
            head: h,
            entry: pre,
            exit: ex,
            merge: outgoing.ok_or("no-result")?,
            state,
            seeds,
            next,
            done,
            body,
            rows,
            load,
            equality,
        })
    }

    pub(crate) fn study_prefix(&mut self) {
        let mode = env::var("STUDY_PREFIX").unwrap_or_default();
        if mode == "off" || mode.is_empty() {
            return;
        }
        let plan = self.plan();
        let mut preds = vec![Vec::new(); self.blocks.len()];
        for (i, &term) in plan.terms.iter().enumerate() {
            if plan.seen[i] {
                for &to in successors(term).iter() {
                    preds[to].push(i);
                }
            }
        }
        let mut work = Vec::new();
        for &b in &plan.layout {
            if !matches!(plan.terms[b],Some(Term::CondBr(_,_,back)) if plan.to(back)==b) {
                continue;
            }
            let count = self.blocks[b]
                .body
                .iter()
                .filter(|&&i| {
                    plan.live[i as usize] && matches!(self.insts[i as usize].op, Op::Select(..))
                })
                .count();
            if count < 24 {
                continue;
            }
            match self.prefix_window(&plan, b, &preds) {
                Ok(w) => {
                    eprintln!(
                        "candidate {} {} {} {}",
                        plan.pos[b],
                        if w.equality { "eq" } else { "uge" },
                        u8::from(w.load.is_some()),
                        w.body.len()
                    );
                    work.push(w);
                }
                Err(why) => eprintln!("decline {} {}", plan.pos[b], why),
            }
        }
        if mode == "scan" {
            return;
        }
        if mode == "checks" {
            for w in &work {
                self.prefix_checks(w, &plan, &preds);
            }
            return;
        }
        assert_eq!(env::var("STUDY_STABLE_INPUTS").as_deref(), Ok("checked"));
        assert!(matches!(mode.as_str(), "eq" | "uge" | "all" | "profile"));
        let mut pick = BTreeSet::new();
        if mode == "profile" {
            for site in env::var("STUDY_PREFIX_PICK").unwrap().split(',') {
                assert!(pick.insert(site.parse::<u64>().unwrap()));
            }
        }
        for w in work {
            let apply = match mode.as_str() {
                "profile" => pick.remove(&plan.pos[w.head]),
                "all" => true,
                _ => (mode == "eq") == w.equality,
            };
            if apply {
                eprintln!("transform {} {}", plan.pos[w.head], w.rows.len());
                self.specialize_prefix(w);
            }
        }
        assert!(pick.is_empty());
    }
    fn specialize_prefix(&mut self, w: Window) {
        // Every real entry executes step one. A reused count access is
        // restricted to the same immutable read with invariant arguments.
        let mut cache = None;
        let mut state = w.seeds;
        let mut finished = None;
        let resolve = |map: &BTreeMap<V, V>, v: V| map.get(&v).copied().unwrap_or(v);
        for step in 1..=7 {
            let mut alias: BTreeMap<V, V> = w.state.into_iter().map(V::Inst).zip(state).collect();
            for &i in &w.body {
                let inst = &self.insts[i as usize];
                let mut op = inst.op.clone();
                let ty = inst.ty;
                let v = V::Inst(i);
                let value = if let Some(known) = cache.filter(|_| Some(i) == w.load) {
                    known
                } else if v == w.next[0] {
                    self.i32(step)
                } else if v == w.next[1] {
                    self.i32(step + 1)
                } else if let Op::Select(c, x, y) = op
                    && let Some(&n) = w.rows.get(&c)
                {
                    resolve(&alias, if n == step { x } else { y })
                } else {
                    map_operands(&mut op, |a| resolve(&alias, a));
                    self.push(w.entry, ty, op)
                };
                if Some(i) == w.load {
                    cache = Some(value)
                }
                alias.insert(v, value);
            }
            let mut update = w.next.map(|v| resolve(&alias, v));
            let mut done = resolve(&alias, w.done);
            if let Some(old) = finished {
                // Keep the bits from the first exit, including signed zero.
                update[2] = self.select(w.entry, old, state[2], update[2]);
                if w.equality {
                    done = self.bin(w.entry, Bin::Or, old, done);
                }
            }
            finished = Some(done);
            state = update;
        }
        // Preserve the original bounded tail. For all legal backedges index
        // is now 8 or larger, so every selector's false operand is sufficient.
        let mut fallback = BTreeMap::new();
        for &i in &w.body {
            let op = &mut self.insts[i as usize].op;
            if let Op::Select(c, _, y) = *op
                && w.rows.contains_key(&c)
            {
                fallback.insert(V::Inst(i), resolve(&fallback, y));
            } else {
                map_operands(op, |v| resolve(&fallback, v));
            }
        }
        let bypass = self.new_block();
        let continued = self.new_block();
        let tail_exit = self.new_block();
        self.terminate(w.entry, Term::CondBr(finished.unwrap(), bypass, continued));
        self.terminate(bypass, Term::Br(w.exit));
        self.terminate(continued, Term::Br(w.head));
        self.terminate(w.head, Term::CondBr(w.done, tail_exit, w.head));
        self.terminate(tail_exit, Term::Br(w.exit));
        for (k, &phi) in w.state.iter().enumerate() {
            self.set_phi(
                V::Inst(phi),
                vec![(state[k], continued), (w.next[k], w.head)],
            );
        }
        let merged = self.phi(w.exit, self.type_of(w.next[2]));
        self.set_phi(merged, vec![(state[2], bypass), (w.next[2], tail_exit)]);
        let Op::Phi(inc) = &mut self.insts[w.merge as usize].op else {
            unreachable!()
        };
        let (value, _) = inc.iter_mut().find(|(_, src)| *src == w.exit).unwrap();
        assert_eq!(*value, w.next[2]);
        *value = merged;
    }
}
