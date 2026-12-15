//! Scratch lifetimes of group-lockstep votes.
use super::*;
use std::collections::{BTreeMap, BTreeSet};

impl Module {
    // The semantic lowering calls this immediately after its second barrier.
    // Stable instruction IDs survive insertions elsewhere in the block.
    pub(crate) fn tag_vote(&mut self, block: usize, begin: V, scratch: V) {
        let V::Inst(start) = begin else { return };
        let Some(&end) = self.blocks[block].body.last() else {
            return;
        };
        self.wave_votes.push((block, start, end, scratch));
    }

    fn vote_rendezvous(&self, id: u32) -> bool {
        let Op::Call(f, args) = &self.insts[id as usize].op else {
            return false;
        };
        self.funcs[*f as usize].name == "dx.op.barrier"
            && matches!(args.as_slice(), [_, V::Const(c)] if matches!(self.consts[*c as usize].1, Const::Int(9)))
    }

    // Resolve a single private allocation and only the sites annotated by
    // lockstep_stay. No pattern matching on textual DXIL, name or shader hash.
    pub(crate) fn color_votes(&mut self, remaining: u32, limit: usize) {
        if self.wave_votes.is_empty() || limit == 0 {
            return;
        }
        let V::Global(g) = self.wave_votes[0].3 else {
            return;
        };
        let ty = self.globals[g as usize].ty;
        let TypeDef::Array(waves, elem) = self.types[ty.0 as usize] else {
            return;
        };
        if waves == 0
            || self.types[elem.0 as usize] != TypeDef::Int(32)
            || self.globals[g as usize].space != 3
        {
            return;
        }
        let cap = limit.min(1 + (remaining / (4 * waves)) as usize);
        let mut first = BTreeMap::new();
        let mut sites = Vec::new();
        let mut tagged = BTreeSet::new();
        for &(block, start, end, ptr) in &self.wave_votes {
            if ptr != V::Global(g) {
                return;
            }
            let body = &self.blocks[block].body;
            let Some(i) = body.iter().position(|&x| x == start) else {
                return;
            };
            let Some(j) = body.iter().position(|&x| x == end) else {
                return;
            };
            if j < i + 5
                || !self.vote_rendezvous(body[i + 2])
                || !self.vote_rendezvous(end)
                || !matches!(self.insts[body[i + 1] as usize].op, Op::Store(V::Inst(p), _) if p == start)
            {
                return;
            }
            let mut geps = Vec::new();
            for &id in &body[i..j] {
                if id == body[i + 1] || id == body[i + 2] {
                    continue;
                }
                match &self.insts[id as usize].op {
                    Op::Gep(_, p, _) if *p == ptr => {
                        geps.push(id);
                        tagged.insert(id);
                    }
                    Op::Load(V::Inst(p)) if geps.contains(p) => {}
                    Op::Bin(Bin::And | Bin::Or, _, _) => {}
                    _ => return,
                }
            }
            if geps.len() < 2 || geps[0] != start {
                return;
            }
            if first.insert(start, sites.len()).is_some() {
                return;
            }
            sites.push((block, j, geps));
        }
        for (i, inst) in self.insts.iter().enumerate() {
            if matches!(inst.op, Op::Gep(_, V::Global(x), _) if x == g)
                && !tagged.contains(&(i as u32))
            {
                return;
            }
        }
        let mut next = vec![BTreeSet::new(); sites.len()];
        for (site, (b, j, _)) in sites.iter().enumerate() {
            let mut todo = vec![(*b, j + 1)];
            let mut seen = BTreeSet::new();
            'path: while let Some((block, pos)) = todo.pop() {
                if !seen.insert((block, pos)) {
                    continue;
                }
                let code = &self.blocks[block];
                for &id in &code.body[pos..] {
                    if let Some(&other) = first.get(&id) {
                        next[site].insert(other);
                        continue 'path;
                    }
                    if self.vote_rendezvous(id) {
                        continue 'path;
                    }
                }
                match code.term {
                    Some(Term::Br(t)) => todo.push((t, 0)),
                    Some(Term::CondBr(_, t, f)) => {
                        todo.push((t, 0));
                        todo.push((f, 0));
                    }
                    Some(Term::Ret) => {}
                    None => return,
                }
            }
        }
        let (color, keep) = assign(&next, cap);
        let n = color.iter().max().unwrap() + 1;
        let mut slots = vec![V::Global(g)];
        for i in 1..n {
            slots.push(self.global(&format!("vote{i}"), ty, 3));
        }
        let mut remove = BTreeSet::new();
        for (i, (b, last, uses)) in sites.iter().enumerate() {
            for &id in uses {
                if let Op::Gep(_, ref mut p, _) = self.insts[id as usize].op {
                    *p = slots[color[i]];
                }
            }
            if !keep[i] {
                remove.insert(self.blocks[*b].body[*last]);
            }
        }
        for block in &mut self.blocks {
            block.body.retain(|id| !remove.contains(id));
        }
    }
}

// A conflict is always resolved at its source. This handles loop self-edges
// and a storage budget too small for a proper coloring.
fn assign(next: &[BTreeSet<usize>], cap: usize) -> (Vec<usize>, Vec<bool>) {
    let mut color = Vec::new();
    for i in 0..next.len() {
        let mut penalty = vec![0; cap];
        for j in 0..i {
            if next[i].contains(&j) || next[j].contains(&i) {
                penalty[color[j]] += 1;
            }
        }
        color.push((0..cap).min_by_key(|c| penalty[*c]).unwrap());
    }
    let keep = next
        .iter()
        .enumerate()
        .map(|(i, dst)| dst.iter().any(|&j| color[i] == color[j]))
        .collect();
    (color, keep)
}

#[test]
fn vote_coloring_all_four_site_directed_graphs() {
    for bits in 0..65536u32 {
        let edges: Vec<_> = (0..4)
            .map(|i| {
                (0..4)
                    .filter(|j| bits & (1 << (4 * i + j)) != 0)
                    .collect::<BTreeSet<usize>>()
            })
            .collect();
        for cap in 1..=4 {
            let (color, keep) = assign(&edges, cap);
            for i in 0..4 {
                assert!(color[i] < cap);
                assert!(keep[i] || edges[i].iter().all(|&j| color[j] != color[i]));
            }
        }
    }
}
