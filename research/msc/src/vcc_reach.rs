use std::{env,fs,path::Path};
use winmac_shader::{
    Container,FourCC,HwStage,native_programs,range,structure::Bool,
    ir::{EXEC,VCC,Reg,Exit}, native::StageIo,
    emit::{Options,translate_with,last_halves_report},
};
fn inspect(dir:&Path,id:&str,touch:&str)->Result<(),Box<dyn std::error::Error>>{
    let bytes=fs::read(dir.join("containers").join(format!("{id}.cdxil")))?;
    let c=Container::parse(&bytes)?;
    let code=c.part(FourCC::DXIL).or(c.part(FourCC::ACCC)).unwrap().data;
    let n=native_programs(code)?.into_iter().find(|n|n.stage==HwStage::Cs).unwrap();
    let (p,st)=range::build(&n.patched_code(),n.wave64,n.vgprs)?;
    let st=st?;
    let width=if n.wave64{64}else{32};
    let StageIo::Cs(cs)=&n.io else{unreachable!()};
    let threads:u32=cs.threads.iter().product();
    let mut rows=Vec::new();
    let mut defs=std::collections::HashMap::new();
    for block in &p.blocks{for i in &block.insts{for &(reg,w) in &i.writes{if reg==Reg::S(VCC){defs.insert(w,i.name());}}}}
    for (b,bb) in p.blocks.iter().enumerate(){
        let Exit::Branch{taken,not_taken}=bb.exit else{continue};
        let inst=bb.insts.last().unwrap();
        let op=inst.name();
        if !matches!(op,"s_cbranch_vccz"|"s_cbranch_vccnz"){continue}
        let exec=inst.read(Reg::S(EXEC)).and_then(|x|st.masks.get(&x)).map(|&m|if m==Bool::TRUE{"full"}else{"partial"}).unwrap_or("unknown");
        let def=inst.read(Reg::S(VCC)).and_then(|x|defs.get(&x)).copied().unwrap_or("other");
        let body=&p.blocks[not_taken];
        let skip=matches!(body.exit,Exit::Jump(x) if x==taken);
        let head=body.insts.first().map(|i|i.name()).unwrap_or("none");
        let writes=body.insts.iter().any(|i|i.write(Reg::S(EXEC)).is_some());
        let prior=bb.insts.iter().rev().nth(1).map(|i|i.name()).unwrap_or("none");
        let reach=st.reach[b]==Bool::TRUE;
        rows.push(format!("{b},{op},{exec},{reach},{def},{prior},{head},{skip},{writes},{taken},{not_taken}"));
    }
    let mut form=String::from("none");
    if !rows.is_empty(){
        let opt=Options{halves_exchange:true,halves_walk:true,halves_whole_wave:true,halves_local:true,
            halves_shared_lds:true,lds_rounds:true,host_wave32:true,narrow_waves:true,
            halves_exec_ballot:true,wide_loads:true,quad_swap:true,..Default::default()};
        let _=translate_with(&bytes,opt)?;
        form=last_halves_report().unwrap_or_default().split_whitespace().next().unwrap().to_string();
    }
    for row in &rows{println!("{id},{touch},{width},{threads},{form},{row}");}
    eprintln!("ok {id} {width} {threads} {form} {}",rows.len());
    Ok(())
}
fn main(){
    let dir=env::args().nth(1).unwrap();
    let list=fs::read_to_string(env::args().nth(2).unwrap()).unwrap();
    println!("hash,touch,width,threads,form,block,branch,exec,reach,producer,prior,then_first,skip,writes_exec,taken,fallthrough");
    for line in list.lines().skip(1){
        let mut words=line.split(',');
        let id=words.next().unwrap();let touch=words.next().unwrap();
        if let Err(err)=inspect(Path::new(&dir),id,touch){eprintln!("error {id} {err}");}
    }
}
