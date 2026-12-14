"""Disposable pre-serialization scratch allocation, independent of the RNE experiment."""
from pathlib import Path
import os,subprocess as sp,shutil,sys
here=Path(__file__).resolve().parents[1]
a=here/'artifacts/vote'
a.mkdir(exist_ok=True)
def git(*args):return sp.check_output(['git',*args],cwd=here.parents[1])
def edit(p,old,new):
    s=p.read_text()
    assert s.count(old)==1,(p,old)
    p.write_text(s.replace(old,new))
def prepare():
    sp.run(['tar','-xf','-','-C',a],input=git('archive','781f76d','Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
    edit(a/'Cargo.toml','"crates/*", "apps/*", "xtask"','"crates/*"')
    install(a)

def install(a,census=False,compile_runner=True):
    emit=a/'crates/winmac-shader/src/emit'
    examples=emit.parents[1]/'examples'
    (examples/'study_layout.rs').write_bytes(git('show','781f76d:crates/winmac-gpu/src/pipeline/layout.rs'))
    for name,dest in [('vote',emit/'bitcode'),('vote_emit',examples)]:
        shutil.copyfile(here/'src'/(name+'.rs'),dest/(name+'.rs'))
    edit(emit/'bitcode.rs','pub(crate) mod opt;', 'pub(crate) mod opt;\nmod vote;')
    edit(emit/'bitcode.rs','pub(crate) struct Module {','pub(crate) struct Module {\n    study_votes: Vec<(usize, u32, u32, V)>,')
    edit(emit/'lower/exchange.rs','''        let rhs = self.s.m.i32(cmp_rhs);''','''        self.s.m.tag_vote(c, own, slots);
        let rhs = self.s.m.i32(cmp_rhs);''')
    edit(emit/'lower/exchange.rs','    bytes: u32,','    pub(super) bytes: u32,')
    edit(emit/'lower/exchange.rs','const SHARED_BYTES:','pub(super) const SHARED_BYTES:')
    edit(emit/'lower.rs','        Ok(Lowered {','''        if let Ok(limit) = std::env::var("STUDY_VOTES") {
            let left = exchange::SHARED_BYTES.saturating_sub(self.s.lds_dwords*4+self.exchange.bytes);
            self.s.m.color_votes(left, limit.parse().unwrap());
        }
        Ok(Lowered {''')
    if census:
        edit(examples/'vote_emit.rs','halves_exchange:true','native_f16_rne:true, halves_exchange:true')
        edit(emit/'bitcode.rs','        let (live, layout) = (&plan.live, &plan.layout);','''        let (live, layout) = (&plan.live, &plan.layout);
        let count = |p: fn(&Op) -> bool| self.insts.iter().zip(live).filter(|(i,l)| **l && p(&i.op)).count();
        let f16 = count(|op| matches!(op,Op::Cast(Cast::FpTrunc,_,)));
        let nbar = self.insts.iter().zip(live).filter(|(i,l)| **l && matches!(i.op, Op::Call(f,_) if self.funcs[f as usize].name=="dx.op.barrier")).count();
        eprintln!("written f16={f16} barriers={nbar}");''')
    if compile_runner:sp.run(['cargo','build','--offline','--quiet','-p','winmac-shader','--example','vote_emit'],cwd=a,check=True)
def emit(h,name,caps):
    fixture=Path.home()/'WinMac/reports/compiler-next/containers'/(h+'.cdxil')
    out=here.parent/'replay/artifacts'
    for n in caps:
        p=out/f'{name}-v{n}.dxil'
        sp.run([a/'target/debug/examples/vote_emit',fixture,p],env=dict(os.environ,STUDY_VOTES=str(n)),check=True)
        print(name,n,p.stat().st_size,flush=True)
        if n==0:
            ref=out/(('A-'+name) if name in ('hair','nohair') else name)
            assert p.read_bytes()==ref.with_suffix('.dxil').read_bytes(),(name,'baseline differs')
if __name__=='__main__':
    prepare()
    emit('0a5ecfee6b79e13b','hair',[0,1,2,3,4,8])
    emit('5cf00dc39042edaf','nohair',[0,4])
