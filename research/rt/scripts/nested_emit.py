"""Private compiler hook and exact comparison with same-source controls."""
from nested_guard import *
from ssa_build import relative,data,os,shutil,environment
import ssa_build
tree=atlas/'compiler';binary=tree/'target/release/examples/vote_emit'
def build():
    if not tree.exists():
        shutil.copytree(ssa_build.tree,tree,ignore=shutil.ignore_patterns('target','*.cdxil','*.dxil','*.ssa'))
    rust=root/'rt/src'
    t=(rust/'ssa_study.rs').read_text()
    i=t.index('            let [dup,red,bc')
    j=t.index('            for id in [dup,red',i)
    code=t[:i]+(rust/'nested_edit.inc').read_text()+t[j:]
    (tree/relative/'bitcode/ssa_study.rs').write_text(code)
    with (ledger/'build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def tools(h):
    label=h+'-nested'
    return atlas/(label+'.dxil'),ledger/(label+'.log')
def emit(h):
    path,log=tools(h)
    env=environment('local',path,True)
    env.pop('STUDY_TRACE',None)
    env['STUDY_MASK_SELECTOR']=str(Path(__file__).resolve())
    with log.open('w') as output:
        sp.run([binary,data/(h+'.cdxil'),rows[h]['mode']],env=env,cwd=tree,stdout=output,stderr=output,check=True,timeout=90)
def panel():
    r=[v for v in csv.DictReader((ledger/'guard.csv').open()) if v['result']=='conditional']
    assert len(set(t['program'] for t in r))==len(r)==19
    return {t['program']:t for t in r}
def check(h,p):
    path,log=tools(h)
    truth=p.get(h)
    assert sha(path.with_suffix('.root'))==sha(file(h,'.root'))
    assert sha(path.with_suffix('.layout'))==sha(direct/(h+'.layout'))
    raw=log.read_text()
    assert raw.count('local-mask local ')==int(bool(truth))
    changed=re.findall(r'^nested (\d+) (\d+) (\d+)$',raw,re.M)
    live=path.with_suffix('.ssa')
    same=sha(path)==sha(file(h,'.dxil'))
    assert sha(file(h,'.dxil'))==rows[h]['dxhash']
    assert same==(sha(live)==sha(direct/(h+'.ssa')))==(not truth)
    if truth:
        assert [('v'+k,'v'+v+'=v'+u) for k,v,u in changed]==[(truth['site'],pair) for pair in truth['pairs'].split()]
        old=GraphSSA(h);z,ind,pairs,_,_=proof(old,truth['site'])
        new=GraphSSA(code=live.read_text())
        edits={z['duplicate']:z['source'],z['union']:z['source'],z['broadcast']:z['remaining'],**dict(pairs)}
        gone={z['duplicate'],old.d[z['duplicate']][4],old.d[z['union']][4]}
        assert old.d.keys()-gone==new.d.keys() and old.br==new.br
        assert {k:v for k,v in old.at.items() if k not in gone}==new.at
        for k in new.d:
            if k in edits:
                assert new.d[k][:4]==['i32','bin','Or',edits[k]] and const(new,new.d[k][4],'i32',0)
            else:assert new.d[k]==old.d[k]
    else:assert not changed
    return [h,len(changed),same,sha(path),sha(live)]
def run(mode,keys):
    p=panel();c=Counter()
    with (ledger/('emit-some.csv' if keys else 'emit.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash inner same dxil live'.split())
        for h in keys or rows:
            if h not in rows:h=identify(h)
            if mode=='emit' and not tools(h)[0].exists():emit(h)
            q=check(h,p);w.writerow(q);c[q[1]]+=1
            if q[1]:print(h,q[1],flush=True)
    print(c,flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:
        for line in select(sys.stdin.read()):print(line)
    elif sys.argv[1]=='build':build()
    else:run(sys.argv[1],sys.argv[2:])

