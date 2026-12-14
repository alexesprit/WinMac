use winmac_shader::emit::{Options,translate_with,root::{Param,ParamKind,RootLayout,Visibility,with_root_signature}};
use std::{env,fs};
fn main(){
    let input=fs::read(env::args().nth(1).unwrap()).unwrap();
    let root=RootLayout{params:vec![
        Param{kind:ParamKind::Constants{dwords:8},register:0,space:0,visibility:Visibility::All},
        Param{kind:ParamKind::Srv,register:255,space:1,visibility:Visibility::All}
    ],samplers:vec![],flags:RootLayout::flags_for(true)}.serialize();
    for host in [true,false] {let opt=Options{f16_host:host,halves_exchange:true,halves_walk:true,halves_whole_wave:true,
        halves_local:true,halves_shared_lds:true,lds_rounds:true,host_wave32:true,
        narrow_waves:true,halves_exec_ballot:true,wide_loads:true,quad_swap:true,..Default::default()};
    let s=translate_with(&input,opt).unwrap();
    let dx=with_root_signature(&s.dxil,&root).unwrap();
    let hash=dx.iter().fold(1469598103934665603u64,|h,b|(h^u64::from(*b)).wrapping_mul(1099511628211));
    println!("size={} fnv={hash:016x} exact_pr58={}",dx.len(),hash==0xe78e489732c0cf68);
    fs::write(if host {"../replay/artifacts/host.dxil"} else {"../replay/artifacts/current.dxil"},dx).unwrap();}
}
