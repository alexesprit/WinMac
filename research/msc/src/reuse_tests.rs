// Injected into a private copy of the original shader test module.
// Each lane gets a label. Rebuild a different EXEC for each label. Return
// count, first lane, and a second first-lane read of another VGPR.
fn rep_words(second:bool,threshold:bool)->Vec<u32>{
    use super::halves_local_tests::{vop2,vop3,v,k,sop1};
    let mut w=PROLOGUE.to_vec();
    w.extend(vop3(16,0x346,1,k(6),v(0)));
    w.push(vop2(16,0x1a,k(2),16));
    w.extend([0xF408_0B02,0xFA00_0020,S_WAITCNT_LGKM,
              0xE030_1000,0x800B_0410,0xBF8C_3F70, // raw SRV label into v4
              0x7e02_0280,0xbe94_0380,vop2(5,0x1d,k(53),0)]); // result=0, iteration=0, v5=lane^53
    let start=w.len();
    w.push(sop1(2,0x04,126));
    w.push(if threshold{0x7da2_0814}else{0x7da4_0814}); // cmpx_lt or cmpx_eq s20,v4
    let branch=w.len();
    w.push(0);
    // Same whole-wave handoff as whole_wave_tests. Active lanes get a defined v2.
    w.extend([sop1(18,0x25,193),0xd501_0002,0x004a_0080,sop1(126,0x04,18),
        sop1(12,0x10,18),0x7e1a_0502,0x8f0d_880d,0x800d_0c0d]);
    if second {
        w.extend([0x7e1c_0505,0x8f0e_900e,0x800d_0e0d]); // second value in bits 16..21
    }
    w.push(0x7e02_020d);
    w[branch]=0xbf88_0000|(w.len()-branch-1) as u32;
    w.push(sop1(126,0x04,2));
    let back=start as i32-(w.len() as i32+3);
    w.extend([0x8014_8114,0xbf0a_c014,0xbf85_0000|(back as u32&65535)]);
    w.push(vop2(1,0x1d,v(0),1)); // inject lane ID to distinguish initially empty lanes
    w.extend(store(1,0));w.push(S_ENDPGM);
    w
}
#[test]
fn emit_rep_cases(){
    let dir=std::path::PathBuf::from(std::env::var_os("HALF_OUT").unwrap());
    let cap=std::env::var("STUDY_REUSE").unwrap();
    for (name,second,threshold,t) in [
        ("pair",true,false,64),("one",false,false,64),("prefix",true,true,64),
        ("branch",true,false,64),("tail",true,false,48),("multiple",true,false,128)
    ] {
        let branch=name=="branch";
        if branch!=std::env::var_os("REP_BRANCH").is_some(){continue;}
        let words=if branch{branch_words()}else{rep_words(second,threshold)};
        let stem=dir.join(format!("rep_{name}_{cap}"));
        let raw=words.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>();
        std::fs::write(stem.with_extension("gfx"),&raw).unwrap();
        let p=ir::build(&raw,true,32).unwrap();
        let listing=p.blocks.iter().flat_map(|b|&b.insts).map(|i|i.machine.text(true)).collect::<Vec<_>>().join("\n");
        std::fs::write(stem.with_extension("asm"),&listing).unwrap();
        eprintln!("start {name} {cap}");
        let dx=match lock_shader(&words,t,0){
            Ok(s)=>s.dxil,Err(err)=>{eprintln!("refused {name} {err}");continue;}
        };
        let form=super::last_halves_report().unwrap_or_default();
        eprintln!("compiled {name} {cap} {form}");
        std::fs::write(stem.with_extension("label"),format!("{name} {t} {form}")).unwrap();
        std::fs::write(stem.with_extension("dxil"),dx).unwrap();
    }
}
fn branch_words()->Vec<u32>{
    use super::halves_local_tests::{vop2,vop3,v,k};
    let mut w=PROLOGUE.to_vec();
    w.extend(vop3(16,0x346,1,k(6),v(0)));
    w.push(vop2(16,0x1a,k(2),16));
    w.extend([0xF408_0B02,0xFA00_0020,S_WAITCNT_LGKM,
              0xE030_1000,0x800B_0410,0xBF8C_3F70,0x7e02_0280,0xbe94_0380]);
    let start=w.len();
    w.push(0x7d84_0814); // v_cmp_eq_u32 vcc,s20,v4
    let branch=w.len();
    w.push(0);
    w.extend([0x7e0c_026a,0x7e0e_026b,0xd760_000c,0x0001_5104]); // v6/v7=lo/hi. s12=lane 40's label
    for lane in [6,7] {
        w.extend(vop3(1,0x346,v(1),k(5),v(1)));
        w.push(vop2(1,0x25,v(lane),1));
    }
    w.push(vop2(1,0x25,12,1));
    w[branch]=0xbf86_0000|(w.len()-branch-1) as u32;
    let back=start as i32-(w.len() as i32+3);
    w.extend([0x8014_8114,0xbf0a_c014,0xbf85_0000|(back as u32&65535)]);
    w.push(vop2(1,0x1d,v(0),1));
    w.extend(store(1,0));w.push(S_ENDPGM);
    w
}
