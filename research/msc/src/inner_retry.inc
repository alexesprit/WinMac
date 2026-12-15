    /// One special case of the retry test. Incoming EXEC and the saved
    /// remaining mask are separate phis. Check both incoming edges by
    /// identity of the data, independently of boolean simplification.
    fn inner_retry(&self,b:usize,access:usize) -> Option<()> {
        let block=&self.p.blocks[b];
        let ops=&block.insts;
        let retry=ops.get(access+1)?;
        let exit=ops.get(access+2)?;
        if block.preds.len()!=2 || ops.len()!=access+3 ||
            retry.name()!="s_andn2_wrexec_b32" || exit.name()!="s_cbranch_execnz" ||
            ops[0].name()!="v_readfirstlane_b32" || ops[1].name()!="v_cmpx_eq_u32" {return None}
        let Fields::Sop{dst:Some(Operand::Scalar{code,dwords:1}),src,..}=&retry.fields else {return None};
        if *code>=106 || !matches!(src.as_slice(),[Operand::Scalar{code:r,dwords:1}] if r==code){return None}
        let (exec,todo)=(Reg::S(EXEC),Reg::S(*code));
        let get=|r| block.phis.iter().find(|phi|phi.reg==r);
        let (ep,tp)=(get(exec)?,get(todo)?);
        if ops[0].read(exec)?!=ep.value || ops[1].read(exec)?!=ep.value ||
           retry.read(todo)?!=tp.value || retry.read(exec)?!=ops[access].read(exec)? ||
           retry.read(exec)?!=ops[1].write(exec)? || exit.read(exec)?!=retry.write(exec)? {return None}
        let back=block.preds.iter().position(|&q|q==b)?;
        let entry=1-back;
        // s_andn2_wrexec_b32 sX,sX writes the same sX & ~EXEC
        // into sX and EXEC on every back edge.
        if ep.args[back]!=retry.write(exec)? || tp.args[back]!=retry.write(todo)? {return None}
        let init=self.defs[tp.args[entry].0 as usize]?;
        if init.0!=block.preds[entry] {return None}
        let mv=self.inst(init);
        if mv.name()!="s_mov_b32" || mv.read(exec)?!=ep.args[entry] ||
            mv.write(todo)?!=tp.args[entry]{return None}
        Some(())
    }
