        if std::env::var_os("STUDY_DIM_TRACE").is_some()
            && accesses.iter().any(|i|t.inst((block,*i)).name()=="image_get_resinfo")
        {
            let result=t.waterfall(block,&accesses,&reads);
            let why=result.as_ref().err().copied().unwrap_or("proved");
            let here=&t.p.blocks[block];
            eprintln!("dimension b{block} accesses {accesses:?} loads {loads:?} reads {reads:?} pred {:?} status {why}",here.preds);
            for (i,v) in here.insts.iter().enumerate() {
                eprintln!("instr {block} {i} {} {} {:?} {:?} {:?}",v.machine.offset,v.name(),v.fields,v.reads,v.writes);
            }
            for phi in &here.phis {
                eprintln!("join {block} {:?} {:?} {:?}",phi.reg,phi.value,phi.args);
            }
            for &pred in &here.preds {
                if pred==block {continue;}
                for v in t.p.blocks[pred].insts.iter().rev().take(6) {
                    eprintln!("pred {pred} {} {} {:?} {:?}",v.machine.offset,v.name(),v.reads,v.writes);
                }
            }
        }
