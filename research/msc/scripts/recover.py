"""Resolve only ambiguous rows from census.py, by exact comparison to returned bitcode."""
from vote import here,install,edit
import os,subprocess as sp,shutil,csv,struct,tempfile
from pathlib import Path
base=here/'artifacts'
dst=base/'candidate-match'
def build():
    shutil.copytree(base/'compiler',dst,ignore=shutil.ignore_patterns('target'),dirs_exist_ok=True)
    install(dst,True,False)
    emit=dst/'crates/winmac-shader/src/emit'
    code=emit/'bitcode.rs'
    edit(code,'    study_votes: Vec<','    study_counts: (usize, usize, usize),\n    study_votes: Vec<')
    edit(emit/'bitcode/vote.rs','        eprintln!("votes=', '''        self.study_counts=(sites.len(), next.iter().map(|v| v.len()).sum(), remove.len());
        eprintln!("votes=''')
    edit(code,'        w.finish()\n','''        let bytes=w.finish();
        if let Ok(path)=std::env::var("RECORD_MODULES") {
            use std::io::Write;
            let mut out=std::fs::OpenOptions::new().append(true).create(true).open(path).unwrap();
            let (v,e,r)=self.study_counts;
            for n in [bytes.len(), f16, v, e, r, nbar] {
                out.write_all(&(n as u64).to_le_bytes()).unwrap();
            }
            out.write_all(&bytes).unwrap();
        }
        bytes
''')
    sp.run(['cargo','build','--offline','--quiet','-p','winmac-shader','--example','vote_emit'],cwd=dst,check=True)
def extract(b):
    def u32(i):return struct.unpack_from('<I',b,i)[0]
    assert b[:4]==b'DXBC'
    parts=[u32(32+i*4) for i in range(u32(28))]
    at,=[o+16 for o in parts if b[o:o+4]==b'DXIL']
    assert b[at:at+4]==b'DXIL'
    p=at+u32(at+8)
    data=b[p:p+u32(at+12)]
    assert data[:4]==b'BC\xc0\xde'
    return data
def run(h,timeout=40):
    exe=dst/'target/debug/examples/vote_emit'
    source=Path.home()/'WinMac/reports/compiler-next/containers'/(h+'.cdxil')
    with tempfile.TemporaryDirectory(dir=dst) as temp:
        output=Path(temp)/'final.dxil'
        modules=Path(temp)/'modules'
        sp.run([exe,source,output],cwd=dst,env=dict(os.environ,STUDY_VOTES='2',RECORD_MODULES=str(modules)),
               check=True,capture_output=True,timeout=timeout)
        bits=extract(output.read_bytes())
        candidates=[]
        with modules.open('rb') as f:
            while desc:=f.read(48):
                n,*counts=struct.unpack('<6Q',desc)
                b=f.read(n);assert len(b)==n
                candidates.append((b==bits,tuple(counts)))
        match={counts for same,counts in candidates if same}
        assert len(match)==1,(h,candidates)
        return [*match.pop(),output.stat().st_size],len(candidates),[i for i,(ok,_) in enumerate(candidates) if ok]
if __name__=='__main__':
    src=here/'raw/coverage.csv'
    data=list(csv.reader(src.open()))
    if not (dst/'compiled').exists():
        build()
        (dst/'compiled').touch()
    if '--build-only' in __import__('sys').argv:raise SystemExit(0)
    assert len(data)==771,'first scan must finish before retrying skipped rows'
    file=here/'raw/matched.csv'
    done={row[0] for row in csv.reader(file.open())} if file.exists() else set()
    with file.open('a') as f:
        w=csv.writer(f)
        for row in data[1:]:
            h=row[0]
            if row[2]!='multiple' or h in done:continue
            counts,n,idx=run(h)
            w.writerow([h,row[1],'ok',*counts,n,' '.join(map(str,idx))]);f.flush()
    matches={r[0]:r[:9] for r in csv.reader(file.open())}
    with (here/'raw/sites.csv').open('w') as f:
        w=csv.writer(f)
        for r in data:w.writerow(matches.get(r[0],r))
    print('resolved',len(matches))
