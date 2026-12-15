        // Local experiment. Preserve the parent sampler selection. Only admit
        // a pure, canonical inner loop whose image offset and descriptor do
        // not have any other SSA uses. The ordinary proof still has to show
        // exact equality, participation and retry.
        else if !p.wave64 && stage == HwStage::Cs
            && std::env::var_os("STUDY_INNER").is_some()
            && accesses.len() == 1 && reads.len() == 2 && loads.len() == 2
        {
            let body=&p.blocks[block];
            let op=&body.insts;
            let access=accesses[0];
            let names:Vec<_>=op.iter().map(Inst::name).collect();
            if !matches!(names.as_slice(),
                ["v_readfirstlane_b32","v_cmpx_eq_u32","s_load_dwordx8",
                 "image_sample_l"|"image_sample_lz","s_andn2_wrexec_b32","s_cbranch_execnz"]
                | ["v_readfirstlane_b32","v_cmpx_eq_u32","s_load_dwordx8","s_load_dwordx4",
                 "image_sample_l"|"image_sample_lz","s_andn2_wrexec_b32","s_cbranch_execnz"]
                | ["v_readfirstlane_b32","v_cmpx_eq_u32","s_load_dwordx4","s_load_dwordx8",
                 "image_sample_l"|"image_sample_lz","s_andn2_wrexec_b32","s_cbranch_execnz"])
                || access!=op.len()-3 {eprintln!("skip shape {block}");continue;}
            let local=op[0].writes[0].1;
            if !reads.contains(&local) {eprintln!("skip local {block}");continue;}
            let Some(&other)=reads.iter().find(|v| **v!=local) else {eprintln!("skip other {block}");continue;};
            let Some((parent,_))=t.defs[other.0 as usize] else {eprintln!("skip parent {block}");continue;};
            if parent==block || !matches!(p.blocks[parent].exit,Exit::Jump(to) if to==block)
               || body.preds.len()!=2 || !body.preds.contains(&block) || !body.preds.contains(&parent) {eprintln!("skip predecessors {block}");continue;}
            let descriptor=|role| {
                let desc=out.descriptors.iter().find(|d| d.site==(block,access) && d.role==role)?;
                let Source::Loaded{load,first:0}=desc.source else {return None};
                let dynamic=out.scalar.iter().find(|s|s.0==load)?.1.dynamic?;
                let Term::Value(value)=t.origin(dynamic) else {return None};
                Some((load,value))
            };
            let Some(image_i)=names.iter().position(|&n|n=="s_load_dwordx8") else {continue};
            if image_i!=access-1 && std::env::var_os("STUDY_REORDER").is_none(){
                eprintln!("skip shape {block}");
                continue;
            }
            let image=(block,image_i);
            if descriptor(Role::Resource)!=Some((image,local))
                || !matches!(descriptor(Role::Sampler),Some((_,v)) if v==other) {eprintln!("skip descriptor {block}");continue;}
            let no_escape=|v:Value,allowed:&[usize]| {
                p.blocks.iter().enumerate().all(|(b,bb)|
                    !bb.phis.iter().any(|phi| phi.args.contains(&v)) &&
                    bb.insts.iter().enumerate().all(|(j,i)|
                        (b==block && allowed.contains(&j)) || !i.reads.iter().any(|r| r.1==v)))
            };
            if !no_escape(local,&[1,image.1])
                || op[image.1].writes.iter().any(|w| !no_escape(w.1,&[access])) {
                    eprintln!("skip escape {block}");
                    if std::env::var_os("EXPLAIN_ESCAPE").is_some() {
                        for v in std::iter::once(local).chain(op[image_i].writes.iter().map(|w|w.1)){
                            for (bb,q) in p.blocks.iter().enumerate(){
                                for phi in &q.phis{
                                    if phi.args.contains(&v){eprintln!("phi {bb} {:?} {:?}",v,phi.reg);}
                                }
                                for (k,i) in q.insts.iter().enumerate(){
                                    if i.reads.iter().any(|r|r.1==v) && (bb!=block || (k!=1 && k!=image_i && k!=access)){
                                        eprintln!("consumer {bb} {:?} {}",v,i.name());
                                    }
                                }
                            }
                        }
                    }
                    continue;
                }
            // Do not let a sample overwrite a source for a later iteration.
            // The guarded write itself reads the old destination for
            // inactive lanes. Inspect explicit coordinates independently.
            let Fields::Image {addr,tfe:false,lwe:false,..}=&op[access].fields else {continue};
            if op[access].writes.iter().any(|w|
                op[..access].iter().any(|i|i.read(w.0).is_some()) ||
                addr.iter().any(|a| match *a {
                    Operand::Vector{reg,dwords}=>(0..dwords).any(|k| Reg::V(reg+k)==w.0),
                    _=>true,
                }))
                {eprintln!("skip operand {block}");continue;}
            match t.waterfall_checked(block,&accesses,&[local],true) {
                Ok(proof) => {
                    eprintln!("inner accepted {block}");
                    out.waterfall.compares.extend(proof.compares);
                    out.waterfall.reads.extend(proof.reads);
                    out.waterfall.loads.push(image);
                }
                Err(reason)=>eprintln!("inner refused {block} {reason}"),
            }
        }
