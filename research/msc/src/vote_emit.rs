use std::{env,fs};
use winmac_shader::emit::{translate_with, Options, root::{Visibility,with_root_signature}};
#[path="study_layout.rs"] mod layout;
fn main(){
    let opt=Options {
        halves_exchange:true, halves_walk:true, halves_whole_wave:true, halves_local:true,
        halves_shared_lds:true, lds_rounds:true, host_wave32:true, narrow_waves:true,
        halves_exec_ballot:true, wide_loads:true, quad_swap:true, ..Default::default()
    };
    let input=fs::read(env::args().nth(1).unwrap()).unwrap();
    let shader=translate_with(&input,opt).unwrap();
    let root=layout::layout(&[(&shader,Visibility::All)],true,true).root.serialize();
    let dx=with_root_signature(&shader.dxil,&root).unwrap();
    fs::write(env::args().nth(2).unwrap(),dx).unwrap();
}
