// Injected into the disposable upstream halves_tests module.
fn lock_shader(words:&[u32],threads:u32,lds:u32)->Result<super::HostShader,crate::ShaderError>{
    let n=native(words,true,threads,lds);
    let dx=crate::dxbc::build(&[]);
    let c=crate::dxbc::Container::parse(&dx)?;
    let p=ir::build(&n.code,n.wave64,n.vgprs)?;
    let st=structure::structure(&p)?;
    let res=resource::track(&p,&n.layout,n.stage,Some(&st))?;
    let io=io::raise(&p,&n)?;
    super::emit_with(&c,&n,&p,&st,&io,&res,super::Options{
        halves_exchange:true, halves_walk:true, halves_whole_wave:true, halves_local:true,
        halves_shared_lds:true, lds_rounds:true, host_wave32:true, narrow_waves:true,
        halves_exec_ballot:true, wide_loads:true, quad_swap:true,..Default::default()
    })
}

fn test_votes(sites:u32,looped:bool,force:bool)->Vec<u32>{
    use super::halves_local_tests::{vop2,k};
    let mut w=PROLOGUE.to_vec();
    w.extend([
        0x3420_0085, // v16 = lane*32
        0xF408_0B02,0xFA00_0020,S_WAITCNT_LGKM, // s44..47 = SRV1
        0x3406_0082, // v3 = lane*4
        0xE030_1000,0x800B_0403,0xBF8C_3F70, // v4 = input[lane]
        0x7e02_0280, // v1 = 0
        0xbe94_0380, // s20 = 0
    ]);
    let header=w.len();
    for j in 0..sites{
        w.push(vop2(5,0x1d,k(((j*13+9)&63) as u16),4)); // xor
        w.push(0x7d84_0a14); // v_cmp_eq_u32 vcc, s20, v5
        w.push((if j%2==0 {0xbf86_0000} else {0xbf87_0000})|1); // vccz or vccnz
        w.push(vop2(1,0x25,k((j+1) as u16),1));
    }
    if force {
        // Force a real cross-half hand-over under a wave-local branch.
        w.extend([0x7d84_0814,0xbf86_0003,0xd760_000c,0x0001_4100,vop2(1,0x25,12,1)]);
    }
    if looped {
        let back=(header as i32)-(w.len() as i32+3);
        w.extend([0x8014_8114,0xbf0a_c014,0xbf85_0000|(back as u32&65535)]); // 64 iterations
    }
    w.extend(store(1,0));w.push(S_ENDPGM);
    w
}
#[test]
fn emit_lock_cases(){
    let dir=std::path::PathBuf::from(std::env::var_os("HALF_OUT").unwrap());
    let cap=std::env::var("STUDY_VOTES").unwrap();
    for (name,sites,looped,force,threads) in [
        ("single",1,true,false,64),("pair",2,true,false,64),("odd",5,true,false,64),
        ("chain",12,true,false,64),("force",6,true,true,64),("tail",5,true,true,48),
        ("flat",12,false,true,64),
    ]{
        let words=test_votes(sites,looped,force);
        let stem=dir.join(format!("lock_{name}_v{cap}"));
        std::fs::write(stem.with_extension("gfx"),words.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>()).unwrap();
        eprintln!("enter case {name} v{cap}");
        let dx=match lock_shader(&words,threads,0){
            Ok(s)=>s.dxil, Err(err)=>{eprintln!("{name} refused: {err}");continue;}
        };
        let form=super::last_halves_report().unwrap_or_default();
        eprintln!("compiled {name} v{cap} {form}");
        std::fs::write(stem.with_extension("label"),format!("{name} {sites} {looped} {force} {threads} {form}")).unwrap();
        std::fs::write(stem.with_extension("dxil"),dx).unwrap();
    }
}
