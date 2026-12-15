// Uses the original GFX10 prologue, native header, and emitter entry.
fn scaled(name:&str,sites:u32)->Vec<u32>{
    use super::halves_local_tests::{vop2,vop3,v,k,sop1};
    let mut w=PROLOGUE.to_vec();
    w.extend(vop3(16,0x346,1,k(6),v(0))); // s1 * 64 + lane
    w.push(vop2(16,0x1a,k(2),16));
    w.extend([0xF408_0B02,0xFA00_0020,S_WAITCNT_LGKM,
              0xE030_1000,0x800B_0410,0xBF8C_3F70, // v4 = in[gid*64 + lane]
              0x7e02_0280,0xbe94_0380]);
    let header=w.len();
    let step=|j:u32,w:&mut Vec<u32>|{
        w.extend(vop3(1,0x346,v(1),k(5),v(1))); // rolling hash h = h*33 + iteration + site
        w.push(vop2(1,0x25,20,1));
        w.push(vop2(1,0x25,k(j as u16+1),1));
    };
    let cmp=|j:u32,w:&mut Vec<u32>|{
        w.push(vop2(5,0x1d,k(((j*13+9)&63) as u16),4));
        w.push(0x7d84_0a14);
    };
    for j in 0..sites{
        cmp(j,&mut w);
        match name{
            "exec"=>{
                w.push(sop1(22,0x24,106)); // s_and_saveexec_b64 s[22:23],vcc
                w.push(0xbf88_0004);
                step(j,&mut w);
                w.push(sop1(126,0x04,22));
            }
            "scc"=>{
                w.push(0x8796_7e6a); // s_and_b64 s[22:23],vcc,exec
                w.push(if j%2==0 {0xbf84_0004}else{0xbf85_0004});
                step(j,&mut w);
            }
            "diamond"=>{
                w.push(0xbf86_000b); // no match, bypass both steps
                step(j,&mut w);
                cmp(j+7,&mut w);
                w.push(0xbf87_0004); // if second predicate is empty
                step(j+7,&mut w);
            }
            _=>{
                w.push(if j%2==0 {0xbf86_0004}else{0xbf87_0004});
                step(j,&mut w);
            }
        }
    }
    if name=="force"{
        w.extend([0x7d84_0814,0xbf86_0003,0xd760_000c,0x0001_4100,vop2(1,0x25,12,1)]);
    }
    let back=(header as i32)-(w.len() as i32+3);
    w.extend([0x8014_8114,0xbf0a_c014,0xbf85_0000|(back as u32&65535)]);
    // Reveal per-lane addressing errors separately from a wrong hash.
    w.push(vop2(1,0x1d,v(0),1));
    w.extend(store(1,0));w.push(S_ENDPGM);
    w
}
#[test]
fn emit_scale_cases(){
    let dir=std::path::PathBuf::from(std::env::var_os("HALF_OUT").unwrap());
    let cap=std::env::var("STUDY_VOTES").unwrap();
    for (name,sites) in [("self",1),("pair",2),("chain",12),("odd",5),("force",6),("diamond",4),("exec",5),("scc",5)] {
        let words=scaled(name,sites);
        let stem=dir.join(format!("large_{name}_v{cap}"));
        let raw=words.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>();
        std::fs::write(stem.with_extension("gfx"),&raw).unwrap();
        let p=ir::build(&raw,true,32).unwrap();
        let listing=p.blocks.iter().flat_map(|b|&b.insts).map(|i|i.machine.text(true)).collect::<Vec<_>>().join("\n");
        std::fs::write(stem.with_extension("asm"),&listing).unwrap();
        eprintln!("enter case {name} v{cap}");
        let dx=match lock_shader(&words,64,0){
            Ok(s)=>s.dxil,Err(err)=>{eprintln!("refused {name} {err}");continue;}
        };
        let form=super::last_halves_report().unwrap_or_default();
        eprintln!("compiled {name} v{cap} {form}");
        std::fs::write(stem.with_extension("label"),format!("{name} {sites} {form}")).unwrap();
        std::fs::write(stem.with_extension("dxil"),dx).unwrap();
    }
}
