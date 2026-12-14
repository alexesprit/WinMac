// Offline fragment ABI: four live-ins v0..3, four live-outs v4..7, full EXEC.
use winmac_shader::{range, gfx10::{Fields, Operand, Encoding},ir::{Reg,Exit}};
use std::collections::HashMap;
fn vector(op:Operand)->Reg {
    let Operand::Vector{reg,dwords:1}=op else {panic!("unsupported operand")};
    Reg::V(reg)
}
fn main(){
    let code:Vec<u8>=(0..4u32).map(|i|0x7e000d00|((4+i)<<17)|i)
        .chain([0xbf810000]).flat_map(u32::to_le_bytes).collect();
    let (p,s)=range::build(&code,false,8).unwrap();
    s.expect("structured control flow");
    eprintln!("bytes={code:02x?}\n{p:#?}");
    assert_eq!(p.blocks.len(),1);
    let b=&p.blocks[0];
    assert!(b.phis.is_empty() && b.exit==Exit::End);
    let mut values=HashMap::new();
    for &(r,v) in &p.inputs {
        if let Reg::V(i @ 0..=3)=r {values.insert(v,format!("%input{i}"));}
    }
    let mut live=HashMap::new();
    for inst in &b.insts{
        if inst.name()=="s_endpgm" {continue}
        let Fields::Valu(f)=&inst.fields else{panic!("unexpected instruction")};
        assert_eq!(inst.machine.encoding,Encoding::Vop1);
        assert_eq!(inst.name(),"v_cvt_f32_u32");
        assert!(f.sdwa.is_none() && f.dpp.is_none() && f.src.len()==1);
        let src=inst.read(vector(f.src[0])).unwrap();
        let dst=vector(f.dst.unwrap());
        let id=inst.write(dst).unwrap();
        println!("  %v{} = uitofp i32 {} to float",id.0,values[&src]);
        println!("  %r{} = bitcast float %v{} to i32",id.0,id.0);
        values.insert(id,format!("%r{}",id.0));
        live.insert(dst,id);
    }
    for i in 0..4 {
        let val=live[&Reg::V(i+4)];
        println!("  store i32 {}, i32 addrspace(1)* %out{i}, align 4",values[&val]);
    }
}
