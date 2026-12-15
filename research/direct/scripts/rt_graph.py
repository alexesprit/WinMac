"""Live pre-serialization graph and root layout of retained RT programs.
Use exactly the original hot_options for THIS corpus, with no research passes.
"""
from module_build import root,tree as base,relative,data,sp,os,sys,shutil,edit,Path
sys.path.insert(0,str(root/'rt/scripts'))
from series import file,sha
import csv,re,collections
rows={q['hash']:q for q in csv.DictReader((root/'rt/raw/series.csv').open())}
a=root/'direct/artifacts/rt'
r=root/'direct/raw/rt'
tree=a/'compiler'
exe=tree/'target/release/examples/vote_emit'
def install():
    for path in [a,r]:path.mkdir(exist_ok=True)
    source=tree/relative
    if not source.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    for t in ['shader.rs','bitcode/study_export.rs']:
        shutil.copyfile(base/relative/t,source/t)
    path=source/'shader.rs'
    text=path.read_text()
    lo=text.index('        if std::env::var_os("STUDY_SSA")')
    hi=text.index('        let passes = self.clean;',lo)
    pos=text.index('        // The flags of what lowering made',hi)
    path.write_text(text[:lo]+text[hi:pos]+text[lo:hi]+text[pos:])
    path=source/'bitcode/study_export.rs'
    edit(path,'            assert!(g.space == 3 && g.init.is_none());','''            if let Some(c)=g.init {
                assert_eq!(g.space,0);
                writeln!(out,"g{i} {} constant {} c{c}",self.study_ty(g.ptr),self.study_ty(g.ty)).unwrap();
                continue;
            }
            assert_eq!(g.space,3);''')
    opt=(root/'direct/src/bin/hot.rs').read_text().split('fn hot_options')[1]
    path=source/'../../examples/vote_emit.rs'
    path.write_text('''use std::{env,fs,path::PathBuf};
use winmac_shader::emit::{translate_with,Options,root::Visibility};
#[path="study_layout.rs"] mod layout;
fn main() {
    let opt=hot_options(env::args().nth(2).unwrap().parse().unwrap());
    let input=fs::read(env::args().nth(1).unwrap()).unwrap();
    let shader=translate_with(&input,opt).unwrap();
    let root=layout::layout(&[(&shader,Visibility::All)],true,true).root.for_stage(Visibility::All);
    let stem=PathBuf::from(env::var_os("STUDY_SSA").unwrap());
    fs::write(stem.with_extension("root"),root.serialize()).unwrap();
    fs::write(stem.with_extension("layout"),format!("{:?}\\n{}\\n",root.params,root.samplers.len())).unwrap();
    assert!(shader.dxil.starts_with(b"compute "));
    fs::write(stem,shader.dxil).unwrap();
}
fn hot_options'''+opt)
    with (r/'build.log').open('w') as out:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=out,stderr=out,check=True)
def export(h):
    p=a/(h+'.ssa')
    env=dict(os.environ,STUDY_SSA=str(p),STUDY_DEMAND='0',STUDY_VOTES='0',STUDY_READERS='off',STUDY_SCOPE='off',STUDY_LDS='off')
    if not p.exists():
        with (r/(h+'.log')).open('w') as log:
            q=sp.run([exe,data/(h+'.cdxil'),rows[h]['mode']],env=env,stdout=log,stderr=log,timeout=180)
        if q.returncode:
            print(h,'export failed',(r/(h+'.log')).read_text()[-200:],flush=True)
            return
    root_ok=p.with_suffix('.root').read_bytes()==file(h,'.root').read_bytes()
    text=p.read_text()
    tally=collections.Counter(re.findall(r' call (dx\.op\.\S+) ',text))
    expected=collections.Counter(re.findall(r'\bcall [^@\n]+@(dx\.op\.[^(]+)\(',file(h,'.dxil.dis').read_text()))
    size=text.splitlines()[0]
    layout,count=p.with_suffix('.layout').read_text().splitlines()
    assert rows[h]['geometry']=='x'.join(size.split()[1:4])
    if tally!=expected:print(h,'delta',tally-expected,expected-tally,flush=True)
    return [h,rows[h]['family'],rows[h]['mode'],root_ok,tally==expected,size.split()[-1],count,sum(tally.values()),len(tally),sha(p),sha(p.with_suffix('.root')),layout]
def batch(keys):
    table=r/'graphs.csv'
    done={x['hash'] for x in csv.DictReader(table.open())} if table.exists() else set()
    with table.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash family mode root_match dxops_match bytes samplers calls distinct ssa roothash layout'.split())
        for h in keys:
            if h in done:continue
            result=export(h)
            if result:
                w.writerow(result);done.add(h)
                if len(done)<8 or len(done)%10==0:print(len(done),result[:9],flush=True)
def review():
    allrows=list(csv.DictReader((r/'graphs.csv').open()))
    print('graphs',len(allrows),'of',len(rows))
    for name in ['root_match','dxops_match','bytes','samplers','layout']:
        c=collections.Counter(x[name] for x in allrows)
        print(name,len(c),c.most_common(3))
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='install':install()
        elif action=='first':batch(list(rows)[:6])
        elif action=='all':batch(rows)
        elif action=='review':review()
        else:raise ValueError(action)
