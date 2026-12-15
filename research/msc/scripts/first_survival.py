"""Trace Wave32 broadcast provenance through the actual final live DXIL set."""
from demand_build import edit,relative,root,Path,sp,shutil,os,sys
from recover import extract
import csv,struct,tempfile
strict='--strict' in sys.argv
tag='first-strict' if strict else 'first-live'
tree=root/'msc/artifacts'/tag
raw=root/'msc/raw'
exe=tree/'target/release/examples/vote_emit'
data=Path.home()/'WinMac/reports/compiler-next/containers'
keys='emitted live full uniform unproved outside guard branch guard_or_outside waterfall unknown'.split()
def build():
    tree.mkdir(parents=True,exist_ok=True)
    git=lambda *a:sp.check_output(['git',*a],cwd=root.parent)
    sp.run(['tar','-xf','-','-C',tree],input=git('archive','781f76d','Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
    edit(tree/'Cargo.toml','"crates/*", "apps/*", "xtask"','"crates/*"')
    e=tree/'crates/winmac-shader/examples'
    e.mkdir(exist_ok=True)
    shutil.copyfile(root/'msc/src/vote_emit.rs',e/'vote_emit.rs')
    (e/'study_layout.rs').write_bytes(git('show','781f76d:crates/winmac-gpu/src/pipeline/layout.rs'))
    if strict:
        edit(e/'vote_emit.rs','halves_exchange:true,','halves_uniform_strict:true,halves_exchange:true,')
    p=tree/relative/'lower.rs'
    edit(p,'    alike: HashSet<Value>,','''    study_uniform: HashSet<Value>,
    study_guard: bool,
    alike: HashSet<Value>,''')
    edit(p,'            alike: if halves {','''            study_guard: false,
            study_uniform: if !x.native.wave64 && x.native.stage == HwStage::Cs { halves::lane_uniform(x) } else { HashSet::new() },
            alike: if halves {''')
    edit(p,'        // A scalar result (`v_readlane`, `v_readfirstlane`) is written','''        self.study_guard = self.x.st.guards[b][i].is_some();
        // A scalar result (`v_readlane`, `v_readfirstlane`) is written''')
    edit(p,'                let r = self.helper_reads_own(a, r);','''                if !self.x.native.wave64 && self.x.native.stage == HwStage::Cs
                    && let Some(&Operand::Vector { reg, .. }) = v.src.first()
                {
                    let uniform = inst.read(Reg::V(reg)).is_some_and(|id| self.study_uniform.contains(&id));
                    let mask = inst.read(Reg::S(EXEC)).and_then(|v| self.x.st.masks.get(&v)).copied();
                    let reach = self.x.st.reach[self.cur_ir];
                    let outside = mask.is_some_and(|m| self.x.st.bools.meet(&[(reach,true),(m,false)]));
                    let waterfall = inst.writes.first().is_some_and(|w| self.x.res.waterfall.reads.contains(&w.1));
                    self.s.m.first_sites.push((r,mask==Some(Bool::TRUE),uniform,outside,
                        self.study_guard,reach!=Bool::TRUE,waterfall,mask.is_none()));
                }
                let r = self.helper_reads_own(a, r);''')
    p=tree/relative/'bitcode.rs'
    edit(p,'pub(crate) struct Module {','''pub(crate) struct Module {
    pub(crate) first_sites: Vec<(V,bool,bool,bool,bool,bool,bool,bool)> ,''')
    edit(p,'        w.finish()\n','''        let bytes=w.finish();
        if let Ok(path)=std::env::var("RECORD_MODULES") {
            use std::io::Write;
            let mut out=std::fs::OpenOptions::new().append(true).create(true).open(path).unwrap();
            let mut counts=[0usize;11];
            counts[0]=self.first_sites.len();
            for &(v,full,uniform,outside,guard,branch,waterfall,unknown) in &self.first_sites {
                if let V::Inst(i)=v && live[i as usize] {
                    assert!(matches!(self.insts[i as usize].op,Op::Call(f, _) if self.funcs[f as usize].name=="dx.op.waveReadLaneFirst.i32"));
                    counts[1]+=1;
                    if waterfall {counts[9]+=1}
                    else if unknown {counts[10]+=1}
                    else if full {counts[2]+=1}
                    else if uniform {counts[3]+=1}
                    else {
                        counts[4]+=1;
                        counts[5]+=outside as usize;
                        counts[6]+=guard as usize;
                        counts[7]+=branch as usize;
                        counts[8]+=(guard || outside) as usize;
                    }
                }
            }
            for n in std::iter::once(bytes.len()).chain(counts) {
                out.write_all(&(n as u64).to_le_bytes()).unwrap();
            }
            out.write_all(&bytes).unwrap();
        }
        bytes
''')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def measure(h,keep=False):
    with tempfile.TemporaryDirectory(dir=tree) as d:
        file=Path(d)/'final.dxil'
        records=Path(d)/'modules'
        p=sp.run([exe,data/(h+'.cdxil'),file],env=dict(os.environ,RECORD_MODULES=str(records)),capture_output=True,timeout=150)
        if p.returncode:raise RuntimeError(p.stderr[-500:])
        want=extract(file.read_bytes())
        same=set()
        with records.open('rb') as stream:
            while buf:=stream.read(8*(1+len(keys))):
                n,*stats=struct.unpack('<'+'Q'*(1+len(keys)),buf)
                m=stream.read(n)
                assert len(m)==n
                if m==want:same.add(tuple(stats))
        assert len(same)==1,(h,same)
        stats=same.pop()
        assert stats[1]==sum(stats[2:5]+stats[9:])
        if keep or stats[8]:shutil.copyfile(file,tree/(h+'.dxil'))
        return [*stats,file.stat().st_size]
if __name__=='__main__':
    if '--build' in sys.argv or not exe.exists():build()
    hot={x['hash'] for x in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
    rows=[x for x in csv.DictReader((raw/'first-reach.csv').open()) if x['width']=='32']
    if strict:rows=[x for x in rows if float(x['touch']) or x['hash'] in hot]
    path=raw/(tag+'.csv')
    seen={x['hash'] for x in csv.DictReader(path.open())} if path.exists() else set()
    with path.open('a') as log,(raw/(tag+'-errors.log')).open('a') as errors:
        w=csv.writer(log)
        if not log.tell():w.writerow(['hash','touch','hot','raw_narrow',*keys,'bytes'])
        for i,x in enumerate(sorted(rows,key=lambda x:(x['hash'] not in hot,-float(x['touch'])))):
            h=x['hash']
            if h in seen:continue
            if i%50==0:print(i,len(rows),flush=True)
            try:w.writerow([h,x['touch'],int(h in hot),x['narrow'],*measure(h,h in hot or strict)])
            except Exception as exc:print(h,repr(exc),file=errors,flush=True)
            log.flush()
