    // A descriptor used as data has no image instruction at this site.
    // Only extend the existing proof for vector extraction of the width.
    if !p.wave64 && stage==HwStage::Cs && !p.thread_counts
        && let Ok(mode)=std::env::var("STUDY_DIM_MODE")
        && matches!(mode.as_str(),"inspect"|"width"|"width-local")
    {
        for (b,blk) in p.blocks.iter().enumerate() {
            if blk.insts.len()!=6 || blk.insts[3].name()!="v_alignbit_b32" {continue}
            match t.dim_loop(&out,b) {
                Ok(mut found)=>{
                    eprintln!("width proof {b} {} {mode}",blk.offset);
                    if mode!="inspect" {
                        out.waterfall.compares.append(&mut found.compares);
                        out.waterfall.reads.append(&mut found.reads);
                        out.waterfall.loads.append(&mut found.loads);
                    }
                }
                Err(e)=>eprintln!("width skip {b} {e}"),
            }
        }
    }
