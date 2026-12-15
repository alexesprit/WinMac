    if std::env::var_os("STUDY_DIM_TRACE").is_some(){
        for (b,blk) in p.blocks.iter().enumerate(){
            if blk.insts.iter().any(|v|v.name().starts_with("v_readfirstlane")){
                eprintln!("first b{b} insts {} pred {:?} lanes {} {:?}",blk.insts.len(),blk.preds,lanes.is_some(),blk.exit);
                if blk.insts.len()>64 {continue;}
                for (i,v) in blk.insts.iter().enumerate(){
                    eprintln!("item {b} {i} {} {} {:?} {:?} {:?}",v.machine.offset,v.name(),v.fields,v.reads,v.writes);
                }
                for x in &blk.phis{eprintln!("join {b} {:?} {:?} {:?}",x.reg,x.value,x.args);}
                for &pre in &blk.preds {
                    if pre==b{continue;}
                    for v in p.blocks[pre].insts.iter().rev().take(5) {
                        eprintln!("incoming {b} {pre} {} {} {:?} {:?}",v.machine.offset,v.name(),v.reads,v.writes);
                    }
                }
            }
        }
    }
