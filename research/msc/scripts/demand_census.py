"""Only test previously counted native-16 producers. Match emitted module bytes."""
from demand_build import install,edit,relative,root
from recover import extract
from pathlib import Path
import subprocess as sp,csv,os,sys,struct,shutil,tempfile
a=root/'msc/artifacts'
r=root/'msc/raw'
tree=a/'demand-match'
exe=tree/'target/release/examples/vote_emit'
data=Path.home()/'WinMac/reports/compiler-next/containers'
def build():
    shutil.copytree(a/'candidate-match',tree,ignore=shutil.ignore_patterns('target'),dirs_exist_ok=True)
    install(tree)
    code=tree/relative/'bitcode.rs'
    edit(code,'for n in [bytes.len(), f16, v, e, r, nbar] {','''let mut selected=0;
            let mut removed=0;
            for &(i,_) in &self.study_halves {
                if !live[i as usize]{continue}
                selected+=1;
                removed+=usize::from(matches!(self.insts[i as usize].op,Op::Bin(Bin::Or,_,_)));
            }
            for n in [bytes.len(), f16, v, e, r, nbar, selected, removed] {''')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def measure(h):
    with tempfile.TemporaryDirectory(dir=tree) as d:
        file=Path(d)/'final.dxil'
        records=Path(d)/'modules'
        env=dict(os.environ,STUDY_VOTES='2',STUDY_DEMAND='1',RECORD_MODULES=str(records))
        p=sp.run([exe,data/(h+'.cdxil'),file],env=env,capture_output=True,timeout=150)
        if p.returncode:raise RuntimeError(p.stderr[-500:])
        want=extract(file.read_bytes())
        same=set()
        with records.open('rb') as stream:
            while buf:=stream.read(64):
                n,*stats=struct.unpack('<8Q',buf)
                m=stream.read(n)
                assert len(m)==n
                if m==want:same.add(tuple(stats))
        assert len(same)==1,(h,same)
        return [*same.pop(),file.stat().st_size]
if __name__=='__main__':
    if not exe.exists() or '--build' in sys.argv:build()
    path=r/'demand-count.csv'
    seen={x['hash'] for x in csv.DictReader(path.open())} if path.exists() else set()
    rows=[x for x in csv.DictReader((r/'joined.csv').open()) if int(x['f16'])]
    with path.open('a') as log:
        w=csv.writer(log)
        if not log.tell():w.writerow('hash touch prev_f16 prev_bytes f16 votes edges barriers_removed barriers signed removed bytes'.split())
        for i,x in enumerate(rows):
            h=x['hash']
            if h in seen:continue
            if i%25==0:print(i,len(rows),flush=True)
            w.writerow([h,x['touch'],x['f16'],x['output_bytes'],*measure(h)])
            log.flush()
