    fn dim_loop(&self,out:&Resources,b:usize)->Result<Waterfall,&'static str>{
        let block=&self.p.blocks[b];
        let ops=&block.insts;
        let names=ops.iter().map(Inst::name).collect::<Vec<_>>();
        if names.as_slice()!=["v_readfirstlane_b32","v_cmpx_eq_u32","s_load_dwordx8",
            "v_alignbit_b32","s_andn2_wrexec_b32","s_cbranch_execnz"] {
            return Err("sequence")
        }
        let local=ops[0].writes.first().ok_or("no index")?.1;
        let source=self.first_lane_source(local).ok_or("unsupported first")?;
        let site=(b,2);
        let addr=out.scalar.iter().find(|e|e.0==site).ok_or("untracked load")?.1;
        if addr.dynamic!=Some(local) || addr.param>=self.layout.len(){return Err("address")}
        let Fields::Smem{data:Some(Operand::Scalar{code:base,dwords:8}),cache,..}=ops[2].fields else{return Err("load")};
        if cache.glc || cache.slc || cache.dlc || base>98 {return Err("noncanonical memory")}
        let Fields::Valu(ref f)=ops[3].fields else{return Err("op")};
        if f.neg!=0 || f.abs!=0 || f.sdwa.is_some() || f.dpp.is_some() ||
            !matches!(f.src.as_slice(),[Operand::Scalar{code:x,dwords:1},Operand::Scalar{code:y,dwords:1},
                Operand::Const(158)] if *x==base+2 && *y==base+1){return Err("width operands")}
        // The previous destination is allowed only for the normal masked write.
        let Some(Operand::Vector{reg,dwords:1})=f.dst else{return Err("destination")};
        if ops[..3].iter().any(|v|v.read(Reg::V(reg)).is_some()) {return Err("index recurrence")}
        let private=|val:Value,ok:&[usize]|self.p.blocks.iter().enumerate().all(|(h,blk)|
            blk.phis.iter().all(|phi|!phi.args.contains(&val)) &&
            blk.insts.iter().enumerate().all(|(i,op)|(h==b && ok.contains(&i)) ||
                !op.reads.iter().any(|w|w.1==val)));
        if !private(local,&[1,2]) || ops[2].writes.iter().any(|w|!private(w.1,&[3])) {return Err("scalar escape")}
        if ops[2].writes.len()!=8 || !ops[2].writes.iter().enumerate().all(|(i,w)|w.0==Reg::S(base+i as u8))
            || (1..=2).any(|j|ops[3].read(Reg::S(base+j))!=ops[2].write(Reg::S(base+j))){return Err("load words")}
        // Require traceable use at the same address. Match the conditions in
        // descriptor_data and reject ambiguity across texture kinds or roles.
        let mut matched=0;
        for desc in &out.descriptors {
            for src in desc.source.leaves(){
                let Source::Loaded{load,first}=*src else{continue};
                if load==site{return Err("descriptor escape")}
                let Some((_,other))=out.scalar.iter().find(|x|x.0==load) else{continue};
                if addr.param!=other.param || addr.offset!=other.offset ||
                    other.dynamic.and_then(|v|self.first_lane_source(v))!=Some(source){continue;}
                let use_op=self.inst(desc.site);
                if first!=0 || desc.role!=Role::Resource || use_op.name()!="image_load"
                    || !matches!(use_op.fields,Fields::Image{dim:0,..}) {return Err("ambiguous kind")}
                matched+=1;
            }
        }
        if matched==0 {return Err("no 1D consumer")}
        self.inner_retry(b,3).ok_or("retry recurrence")?;
        let mut proof=self.waterfall(b,&[3],&[local])?;
        if proof.reads!=[local] || proof.compares!=[(b,1)] {return Err("unexpected proof")}
        proof.loads.push(site);
        Ok(proof)
    }
