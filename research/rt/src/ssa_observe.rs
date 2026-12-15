// Diagnostic for one inspected graph and two integer views. These outputs
// deliberately carry ballots. This module is absent from the optimizer.
use super::*;

impl Module {
    fn trace_merge(&mut self, plan: &Plan, at: usize, template: usize, vals: &[(u64,V)]) -> V {
        let dest = plan.layout[at];
        assert!(self.blocks[dest].phis.contains(&(template as u32)));
        let Op::Phi(edges) = &self.insts[template].op else { panic!() };
        let pairs = edges.iter().filter(|(_,b)| plan.edge_fast(*b,dest)).map(|&(_,b)| {
            let source = plan.src_pos[b];
            let value = vals.iter().find(|(p,_)| *p==source).unwrap().1;
            (value,b)
        }).collect::<Vec<_>>();
        assert_eq!(pairs.len(), vals.len());
        let ty=self.int(32);
        let x=self.phi(dest,ty);
        self.set_phi(x,pairs);
        x
    }

    fn trace_ballot(&mut self, b: usize) -> V {
        let f=self.funcs.iter().position(|f|f.name=="dx.op.waveActiveBallot").unwrap();
        let mask=vec![self.i32(116),self.bool(true)];
        let vote=self.call(b,V::Func(f as u32),mask);
        self.extract(b,vote,0)
    }

    fn trace_out(&mut self,p:&Plan, trace:V, store:usize, original:u32) {
        let zero=self.i32(0);
        let a=self.trace_merge(p,1163,81429,&[(1162,zero),(1111,zero),(1161,trace)]);
        let b=self.trace_merge(p,1186,84400,&[(1185,zero),(1183,a),(1182,a)]);
        let c=self.trace_merge(p,1190,84773,&[(555,zero),(1189,b)]);
        let d=self.trace_merge(p,1364,89174,&[(1363,zero),(1355,c)]);
        let v=self.bin(p.layout[1364],Bin::Xor,d,V::Inst(original));
        let Op::Call(f,args)=&mut self.insts[store].op else {panic!()};
        assert_eq!(self.funcs[*f as usize].name,"dx.op.bufferStore.i32");
        assert_eq!(args[4],V::Inst(original));
        args[4]=v;
    }

    pub(crate) fn study_observe(&mut self) {
        let p=self.plan();
        assert_eq!(p.layout.len(),1373);
        let zero=self.i32(0);
        let all=self.i32(u32::MAX);
        // Inner membership is a positive control. The final ballot for each
        // lane is forwarded through later empty visits of the outer loop.
        let m=self.trace_ballot(p.layout[1126]);
        let early=self.trace_merge(&p,1113,27,&[(1112,zero),(1160,zero)]);
        let inside=self.trace_merge(&p,1124,28,&[(1123,early),(1157,zero)]);
        let step=self.trace_merge(&p,1156,81345,&[(1125,inside),(1155,m)]);
        let seen=self.trace_merge(&p,1160,81387,&[(1159,early),(1158,step)]);
        let exits=self.trace_merge(&p,1113,27,&[(1112,all),(1160,all)]);
        let active=self.trace_ballot(p.layout[1160]);
        let remain=self.bin(p.layout[1160],Bin::And,exits,active);
        for (phi,val,edge) in [(early,seen,1160),(inside,step,1157),(exits,remain,1160)] {
            let V::Inst(x)=phi else {panic!()};
            let Op::Phi(ref mut args)=self.insts[x as usize].op else {panic!()};
            args.iter_mut().find(|(_,b)|p.src_pos[*b]==edge).unwrap().0=val;
        }
        self.trace_out(&p,seen,89241,89175);
        self.trace_out(&p,remain,89209,89179);
    }
}
