        if self.x.res.waterfall.study_images.contains(&(b,i))
            && std::env::var_os("STUDY_GUARD").is_some()
            && !self.x.view_marks && !self.x.mac.min_gather
            && matches!(inst.name(),"image_sample_l"|"image_sample_lz")
            && matches!(inst.fields,Fields::Image { dim:1,tfe:false,lwe:false,.. })
            && let Some(g)=self.guard(b,i)?
        {
            let mut previous=Vec::new();
            for &(reg,_) in &inst.writes {
                if !matches!(reg,Reg::V(_)) {return Err("unexpected sample destination")}
                // Mirror write_placed. Missing old bits are zero.
                let o=inst.read(reg);
                let read=o.is_some_and(|v|self.read_phis.contains(&v));
                let val=match o.map(|v|self.i32_of(v)) {
                    Some(Ok(v))=>v,
                    _=>self.s.m.i32(0),
                };
                if let Some(v)=o.filter(|_|!read) {self.read_phis.remove(&v);}
                previous.push(val);
            }
            let at=self.begin_guarded(Some(g));
            self.s.texture_reads.clear();
            self.image_op(inst,b,i,true)?;
            self.s.texture_reads.clear();
            let mut pairs=Vec::new();
            for (&(_,id),old) in inst.writes.iter().zip(previous) {
                pairs.push((self.i32_of(id)?,old));
            }
            let merged=self.end_guarded(at,&pairs);
            for (&(_,id),x) in inst.writes.iter().zip(merged){
                self.vals.insert(id,Val::I32(x));
            }
            eprintln!("inner guarded {b}");
            return Ok(())
        }
