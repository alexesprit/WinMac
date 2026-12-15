"""Handle anonymous CAS results, plus the launcher descriptor-as-data case.
Other rejections remain recorded in registered.csv with the original failure.
"""
from compute_census import *
more=cg/'more';rec=cr/'more'
copy=more/'compiler';tool=copy/exe.relative_to(tree)
def build_more():
    for f in (more,rec):f.mkdir(exist_ok=True)
    if not copy.exists():
        shutil.copytree(tree,copy,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    rel=Path(graph.relative)
    for file,needle,insert in [
      ('bitcode/study_export.rs','            TypeDef::Struct(Some(s), _) => s.clone(),',
       '            TypeDef::Struct(None, fields) => format!("{{{}}}",fields.iter().map(|t| self.study_ty(*t)).collect::<Vec<_>>().join(",")),'),
      ('../../examples/vote_emit.rs','        halves_exchange: true,',
       '        descriptor_as_data: env::var_os("STUDY_AS_DATA").is_some(),')]:
        f=rel/file;src=(tree/f).read_text();assert src.count(needle)==1
        (copy/f).write_text(src.replace(needle,insert+'\n'+needle))
    with (rec/'build.log').open('w') as out:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=copy,stdout=out,stderr=out,check=True)
def profile_cost():
    lines=(profile/'cost.txt').read_text().split('hash             program\n')[1].split('Focus')[0].splitlines()
    cost={}
    for line in lines:
        if not line.strip():continue
        ms,calls,u,total,n,reports,h,name=line.split()
        assert h not in cost
        cost[h]=float(total)/531
    assert len(cost)==635
    return cost
def extra(h,reason,mode):
    before=json.loads((logs/(h+'.json')).read_text());env=dict(before['env'])
    p=more/(h+'.ssa');env['STUDY_SSA']=str(p)
    if reason=='descriptor':env['STUDY_AS_DATA']='1'
    cmd=[str(tool),*before['cmd'][1:]]
    f=rec/(h+'.json')
    if mode=='run' and not f.exists():
        assert not p.exists() and 'STUDY_AS_DATA' not in os.environ
        z=sp.run(cmd,env=dict(os.environ,**env),capture_output=True,text=True,timeout=45)
        f.write_text(json.dumps(dict(code=z.returncode,note=z.stdout+z.stderr,cmd=cmd,env=env,src=before['src'],exe=sha(tool)),indent=2))
    obj=json.loads(f.read_text())
    assert obj['src']==sha(Path(cmd[1])) and obj['exe']==sha(tool) and obj['env']==env and obj['cmd']==cmd
    assert obj['code']==0,obj['note']
    if reason=='control':
        for ext in ['.ssa','.root','.layout']:assert sha(p.with_suffix(ext))==sha(path(h).with_suffix(ext))
    return p
def extended(mode):
    seen=read(cr/'registered.csv')
    cost=profile_cost()
    records=[];fail=Counter()
    control=next(x['hash'] for x in seen if x['reuse']=='rest' and x['status']=='0' and int(x['local'])>0)
    for x in seen:
        h=x['hash'];why='original';p=path(h)
        if x['status']!='0':
            note=json.loads((logs/(h+'.json')).read_text())['note']
            if 'Struct(None' in note:why='struct'
            elif 'a descriptor read only as data' in note:why='descriptor'
            else:
                assert 'lane-mask join of an untracked mask' in note
                fail['mask']+=1
                continue
            p=extra(h,why,mode)
        if h==control:extra(h,'control',mode)
        if why=='original':
            fields=[x[k] for k in 'shape lds typed raw images global local cas graph root'.split()]
        else:
            b=p.read_bytes();line=b.split(b'\n',1)[0].decode().split()
            fields=['x'.join(line[1:4]),line[4],b.count(b' call dx.op.bufferStore.'),b.count(b' call dx.op.rawBufferStore.'),
                    b.count(b' call dx.op.textureStore.'),b.count(b' call dx.op.atomic'),b.count(b' atomic '),b.count(b' cmpxchg '),sha(p),sha(p.with_suffix('.root'))]
            print(h,why,fields[:8])
        records.append([h,x['name'],why,cost.get(h,''),x['rdna_stores'],x['rdna_add'],str(p.relative_to(root)),*fields])
    store_table(cr/'graphs-all.csv','hash name method prior_ms rdna_stores rdna_add file shape lds typed raw images global local cas graph root',records,mode)
    measured=[x for x in records if x[3]!='']
    print('retained',len(records),'measured',len(measured),sum(x[3] for x in measured),'missing',fail,'writers',sum(int(x[4])>0 for x in records))
def load_all(q):
    p=Program.__new__(Program)
    ctor=Program.__init__
    fn=FunctionType(ctor.__code__,dict(ctor.__globals__,direct=(root/q['file']).parent))
    fn(p,q['hash'])
    return p
if __name__=='__main__':
    for x in sys.argv[1:]:
        if x=='build':build_more()
        else:extended(x)
