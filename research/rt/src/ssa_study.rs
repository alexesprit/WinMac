// Private experiment. Select only from this module's live layout. Never reuse a
// previous module's instruction numbers. No runtime switch is installed.
use super::*;
use std::{env, io::Write, process::{Command, Stdio}};

impl Module {
    pub(crate) fn study_local_masks(&mut self, size: [u32;3], lds: u32, ud: u32) {
        let Ok(mode) = env::var("STUDY_MASK_MODE") else { return };
        if mode == "off" { return; }
        assert!(matches!(mode.as_str(), "inspect"|"first"|"local"|"owned"|"compact"));
        let mut child = Command::new(env::var_os("STUDY_MASK_PYTHON").unwrap())
            .arg(env::var_os("STUDY_MASK_SELECTOR").unwrap())
            .stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
        child.stdin.take().unwrap().write_all(&self.study_export(size, lds, ud)).unwrap();
        let out=child.wait_with_output().unwrap();
        assert!(out.status.success());
        let mut seen=std::collections::BTreeSet::new();
        for line in std::str::from_utf8(&out.stdout).unwrap().lines() {
            let [dup,red,bc,src,phi,guard,bit,clear,last]:[u32;9]=line.split_whitespace()
                .map(|x|x.parse::<u32>().unwrap()).collect::<Vec<_>>().try_into().unwrap();
            for id in [dup,red,bc,guard,bit,clear,last] { assert!(seen.insert(id)); }
            for id in [dup,red,bc] {
                let Op::Call(f,args)=&self.insts[id as usize].op else {panic!("expected wave op")};
                let name=&self.funcs[*f as usize].name;
                if id==bc {
                    assert_eq!(name,"dx.op.waveReadLaneFirst.i32");
                    assert_eq!(args[1],V::Inst(phi));
                } else {
                    assert_eq!(name,"dx.op.waveActiveBit.i32");
                    let V::Inst(a)=args[1] else {panic!("expected select")};
                    let Op::Select(_,v,_)=&self.insts[a as usize].op else {panic!("expected active value")};
                    assert_eq!(*v,V::Inst(src));
                }
            }
            eprintln!("local-mask {} {red} {bc} {src}",mode);
            if mode=="inspect" {continue;}
            assert_eq!(env::var("STUDY_STABLE_INPUTS").as_deref(),Ok("checked"));
            let zero=self.i32(0);
            let or0=|id|Op::Bin(Bin::Or,V::Inst(id),zero);
            self.insts[bc as usize].op=or0(phi);
            if mode=="first" {continue;}
            for id in [dup,red] { self.insts[id as usize].op=or0(src); }
            if mode=="local" {continue;}
            // Every low bit of the lane's remaining mask is owned by that lane.
            self.insts[guard as usize].op=Op::Cmp(pred::EQ,zero,zero);
            if mode=="owned" {continue;}
            // The membership test was the final outside use of the shifted bit.
            // Reuse its position, already before both consumers.
            let neg=self.i32(u32::MAX);
            self.insts[bit as usize].op=Op::Bin(Bin::Add,V::Inst(bc),neg);
            self.insts[clear as usize].op=Op::Bin(Bin::And,V::Inst(bc),V::Inst(bit));
            self.insts[last as usize].op=Op::Cmp(pred::EQ,V::Inst(clear),zero);
        }
    }
}
