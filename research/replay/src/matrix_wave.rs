// Build only in the isolated compiler copy. No game bytes are printed here.
use winmac_shader::{Container, FourCC, emit, native_programs, range};
fn main() {
    let data = std::fs::read(std::env::args_os().nth(1).unwrap()).unwrap();
    let container = Container::parse(&data).unwrap();
    let body = container.part(FourCC::DXIL).or(container.part(FourCC::ACCC)).unwrap();
    let mut programs = native_programs(body.data).unwrap();
    assert_eq!(programs.len(), 1);
    let n = programs.remove(0);
    let (ir, _) = range::build(&n.patched_code(),n.wave64,n.vgprs).unwrap();
    println!("native {:?} {}", n.stage, if n.wave64 {64} else {32});
    emit::inspect_half_sections(&ir);
}
