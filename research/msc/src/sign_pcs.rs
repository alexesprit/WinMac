// Inspect the decoder's complete instruction forms for the unary control runs.
use std::{env, fs, path::Path};
use winmac_shader::{Container, FourCC, HwStage, native_programs};
use winmac_shader::gfx10::{self,Fields};

fn main() {
    println!("hash,wave64,pc,operation,encoding,bytes,abs,neg,offset,patched");
    for f in env::args().skip(1) {
        let key=Path::new(&f).file_stem().unwrap().to_str().unwrap();
        let source=fs::read(&f).unwrap();
        let c=Container::parse(&source).unwrap();
        let part=c.part(FourCC::DXIL).or(c.part(FourCC::ACCC)).unwrap();
        let progs=native_programs(part.data).unwrap();
        let mut kernels=progs.iter().filter(|p|p.stage==HwStage::Cs);
        let p=kernels.next().unwrap();
        assert!(kernels.next().is_none());
        let pc:Vec<_>=source.windows(p.code.len()).enumerate().filter(|(_,x)|*x==p.code).map(|(i,_)|i).collect();
        let live=p.patched_code();
        for ins in gfx10::decode(&live).unwrap() {
            let Some(op @ ("v_exp_f32"|"v_log_f32"|"v_rsq_f32"|"v_rcp_f32"))=ins.name() else {continue};
            let Fields::Valu(v)=ins.fields(p.wave64) else {unreachable!()};
            println!("{key},{},{},{op},{:?},{},{},{},{},{}",p.wave64,ins.offset,ins.encoding,
                ins.words.len()*4,v.abs,v.neg,
                if pc.len()==1 {(pc[0]+ins.offset).to_string()} else {String::new()},p.code!=live);
        }
    }
}
