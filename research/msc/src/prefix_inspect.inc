// Standalone research copy only. Inspect live blocks after WinMac cleaning and
// edge folding. In particular, a printed self edge may have a physical latch.
use super::super::*;
use super::map_operands;
use std::collections::{BTreeMap,BTreeSet};
use std::env;

impl Module {
    pub(crate) fn study_prefix(&mut self) {
        let mode=env::var("STUDY_PREFIX").unwrap_or_default();
        if mode=="off" || mode.is_empty() {return}
        let plan=self.plan();
        for &b in &plan.layout {
            let Some(Term::CondBr(c,ex,back))=plan.terms[b] else {continue};
            let block=&self.blocks[b];
            let live=|i: &&u32|plan.live[**i as usize];
            let phis=block.phis.iter().filter(live).copied().collect::<Vec<_>>();
            if plan.to(back)!=b || phis.len()!=3 {continue}
            let body=block.body.iter().filter(live).copied().collect::<Vec<_>>();
            let choices=body.iter().filter(|i|matches!(self.insts[**i as usize].op,Op::Select(..))).count();
            if choices<24 {continue}
            eprintln!("header {} raw {b} cond {c:?} exit {ex}/{} latch {back}/{} choices {choices}",plan.pos[b],plan.to(ex),plan.to(back));
            for i in &phis {
                if let Op::Phi(v)=&self.insts[*i as usize].op {
                    for (k,p) in v {
                        eprintln!("  phi {i} {k:?} from {p} src {} term {:?} live {}",plan.src(*p),self.blocks[*p].term,plan.edge_fast(*p,b));
                    }
                }
            }
            eprintln!("  exit block {:?} {}",self.blocks[ex].term,self.blocks[ex].body.len());
        }
    }
}
