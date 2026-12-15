"""Test which guarded reads can be explicitly indexed and inspect affected AIR."""
from first_survival import root,raw,relative,sp,os,shutil,sys,csv,Path,edit,data
import re
a=root/'msc/artifacts'
tree=a/'first-panel'
src=a/'first-strict'
d=tree/'programs'
table=[x for x in csv.DictReader((raw/'first-strict.csv').open()) if int(x['guard'])]
def build():
    shutil.copytree(src,tree,dirs_exist_ok=True,ignore=shutil.ignore_patterns('target','*.dxil'))
    d.mkdir(exist_ok=True)
    p=tree/relative/'lower.rs'
    trigger='                n.starts_with("ds_swizzle")'
    edit(p,trigger,trigger+'''
                    || (!x.native.wave64 && x.host_wave32 && n=="v_readfirstlane_b32"
                        && std::env::var_os("STUDY_FIRST").is_some())''')
    mark='                // shortcut: without console lanes, the first lane of the host'
    snippet=(root/'msc/src/first.inc').read_text().replace('&& matches!(v.src.first(), Some(&Operand::Vector { .. }))','''&& self.study_guard
                    && let Some(&Operand::Vector { reg, .. }) = v.src.first()
                    && !inst.read(Reg::V(reg)).is_some_and(|v| self.study_uniform.contains(&v))
                    && !inst.writes.first().is_some_and(|w| self.x.res.waterfall.reads.contains(&w.1))''')
    trace='''                    let arg=inst.read(Reg::V(reg)).unwrap();
                    let val=inst.writes[0].1;
                    let find = |id| self.x.p.blocks.iter().flat_map(|b|b.insts.iter())
                        .find(|i| i.writes.iter().any(|w| w.1 == id)).map(|i| i.name()).unwrap_or("phi_or_input");
                    let consumers=self.x.p.blocks.iter().flat_map(|b|b.insts.iter())
                        .filter(|i| i.reads.iter().any(|r|r.1==val)).map(|i|i.name()).collect::<Vec<_>>();
                    eprintln!("read {} {} {:?} {} {} {:?}",self.cur_ir,inst.machine.offset,inst.read(Reg::S(EXEC)),reg,find(arg),consumers);
'''
    edit(p,mark,snippet.replace('                    eprintln!("selected explicit first");',trace)+mark)
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
    for row in table:
        h=row['hash']
        shutil.copyfile(src/(h+'.dxil'),d/(h+'-base.dxil'))
        f=d/(h+'-indexed.dxil')
        with (d/(h+'.log')).open('w') as log:
            sp.run([tree/'target/release/examples/vote_emit',data/(h+'.cdxil'),f],env=dict(os.environ,STUDY_FIRST='1'),stderr=log,check=True)
        print(h,row['guard'],f.stat().st_size-int(row['bytes']),flush=True)
def convert():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--first-panel',*[p.stem for p in sorted(d.glob('*.dxil'))]],check=True)
def archive():
    with (raw/'first-panel.csv').open('w',buffering=1) as log:
        w=csv.writer(log)
        w.writerow('hash variant xyz dxil_B mtlb_B main_B tg_B dx_first dx_lane dx_ballot dx_ctz air_first air_lane air_ballot air_ctz'.split())
        for f in sorted(d.glob('*.dxil')):
            h,mode=f.stem.split('-')
            lib=f.with_suffix('.metallib')
            dx=Path(str(f)+'.dis').read_text()
            ir=f.with_name(f.stem+'-typed.original.ll').read_text()
            shape=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
            simd,tg=sp.check_output([a/'archive-panel',*shape,lib],text=True).strip().split(',')
            assert int(simd)==32
            ar=Path(str(lib)+'.archive')
            sp.run([root/'agx/scripts/extract',ar],check=True,stdout=sp.DEVNULL)
            body=Path(str(ar)+'.bin').read_bytes()
            def counts(ll,*ops):
                return [sum('call ' in line and op in line for line in ll.splitlines()) for op in ops]
            w.writerow([h,mode,'x'.join(shape),f.stat().st_size,lib.stat().st_size,len(body),tg,
                        *counts(dx,'@dx.op.waveReadLaneFirst','@dx.op.waveReadLaneAt','@dx.op.waveActiveBallot','@dx.op.unaryBits.i32(i32 32,'),
                        *counts(ir,'@air.simd_broadcast_first','@air.simd_shuffle','@air.simd_ballot','ctz')])
if __name__=='__main__':{'build':build,'convert':convert,'archive':archive}[sys.argv[1]]()
