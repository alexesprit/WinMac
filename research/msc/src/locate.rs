// Inspect the private fixture through WinMac's entry selection and GFX10 decoder.
use std::{env,fs};
use winmac_shader::{Container,FourCC,HwStage,native_programs};
use winmac_shader::gfx10::{self,Fields};
fn main() {
    let input = fs::read(env::args().nth(1).unwrap()).unwrap();
    let c=Container::parse(&input).unwrap();
    let part=c.part(FourCC::DXIL).or(c.part(FourCC::ACCC)).unwrap();
    let p=native_programs(part.data).unwrap().into_iter().find(|p| p.stage==HwStage::Cs).unwrap();
    assert_eq!(p.code,p.patched_code());
    let offsets:Vec<_>=input.windows(p.code.len()).enumerate().filter(|(_,x)|*x==p.code).map(|(i,_)|i).collect();
    let ins=gfx10::decode(&p.code).unwrap();
    eprintln!("wave64={} vgprs={} instructions={} code_offsets={offsets:?}",p.wave64,p.vgprs,ins.len());
    println!("pc,container_offset,operation,bytes,neg,neg_hi,opsel,opsel_hi");
    for inst in ins {
        let name=inst.name().unwrap_or("unknown");
        if !name.contains("f16") {continue;}
        let Fields::Valu(v)=inst.fields(p.wave64) else {continue};
        println!("{},{},{},{},{},{},{},{}",inst.offset,offsets.first().map(|p|(p+inst.offset).to_string()).unwrap_or_default(),name,inst.words.len()*4,v.neg,v.neg_hi,v.opsel,v.opsel_hi);
    }
}
