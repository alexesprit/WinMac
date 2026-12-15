"""Inventory-only export of atomic sites and global tables in a temporary source tree.
It is never passed to the direct AIR emitter. Existing tools remain unchanged.
"""
from matrix_inputs import *
from fc_control import once
import matrix_scan as scan
relative=Path('crates/winmac-shader/src/emit/bitcode/study_export.rs')
tree=root/'direct/artifacts/module/compiler'
def patch(original):
    s=once(original,'assert!(g.space == 3 && g.init.is_none());','''if g.space != 3 || g.init.is_some() {
                writeln!(out, "g{i} {} data {} {} {:?}", self.study_ty(g.ptr),
                    self.study_ty(g.ty), g.space, g.init).unwrap();
                continue;
            }''')
    s=once(s,'_ => panic!("unsupported type {:?}", self.types[ty.0 as usize]),',
        '''TypeDef::Struct(None, fields) => format!("anon{}", fields.len()),
            _ => panic!("unsupported type {:?}", self.types[ty.0 as usize]),''')
    return once(s,'_ => panic!("unsupported effect {:?}", inst.op),',
        '''Op::AtomicRmw(op,p,v) => format!("atomic {op:?} {} {}",val(*p),val(*v)),
                    Op::CmpXchg(p,c,n) => format!("cmpxchg {} {} {}",val(*p),val(*c),val(*n)),''')
def build(task,tag):
    out=data/tag;dest=raw/tag
    if task=='run':
        for d in out,dest:d.mkdir(exist_ok=True)
    sources=[tree/'Cargo.toml',tree/'Cargo.lock',*sorted((tree/'crates').rglob('*.rs')),*sorted((tree/'crates').rglob('Cargo.toml'))]
    assert all(f.is_file()and not f.is_symlink()for f in sources)
    exe=out/'survey_emit'
    modified=patch((tree/relative).read_text())
    assign(task,out/'study_export.rs',modified)
    cmd=['cargo','build','--offline','--locked','--release','-q','-p','winmac-shader','--example','vote_emit']
    if task=='run'and not exe.exists():
        with tempfile.TemporaryDirectory(dir=out)as wd:
            work=Path(wd)
            for f in sources:
                local=work/f.relative_to(tree)
                local.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(f,local)
            (work/relative).write_text(modified)
            with (dest/'compile.log').open('x')as log:
                sp.run(cmd,cwd=work,env=dict(os.environ,CARGO_TARGET_DIR=str(work/'target')),
                       stdout=log,stderr=sp.STDOUT,check=True,timeout=300)
            shutil.copy2(work/'target/release/examples/vote_emit',exe)
    manifest=dict(cmd=cmd,compiler=sha(exe),patch=sha(out/'study_export.rs'),
        upstream={str(f.relative_to(tree)):sha(f)for f in sources})
    assign(task,dest/'build.json',json.dumps(manifest,indent=2))
    return exe,dest
def run(task,tag):
    exe,dest=build(task,tag)
    prior=[json.loads(q)for q in (raw/'survey-graph.jsonl').read_text().splitlines()]
    refused={q[0]for q in prior if q[3][0]=='refused'}
    assert len(refused)==482 and len(prior)==2734
    index={r['hash']:r for r in rows(raw/'coverage.csv')}
    output=dest/'additional.jsonl'
    known={}
    if output.exists():
        for line in output.read_text().splitlines():
            item=json.loads(line)
            assert item[0]not in known
            known[item[0]]=item
    if task=='run'and set(known)!=refused:
        with tempfile.TemporaryDirectory(dir=data/tag)as temp,output.open('a')as record:
            for h in sorted(refused):
                if h in known:continue
                f=Path(temp)/(h+'.ssa')
                source=reports/'containers'/(h+'.cdxil')
                assert sha(source)==index[h]['digest']
                env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
                result=sp.run([exe,source],env=dict(env,STUDY_SSA=str(f),STUDY_VOTES='2',STUDY_DEMAND='1',STUDY_LDS='off',
                    STUDY_SCOPE='off',STUDY_READERS='off'),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
                if f.is_file():
                    assert result.returncode==0
                    text=f.read_text();graph=sha(f)
                    item=[h,index[h]['digest'],graph,scan.analyze(text),'']
                    f.unlink()
                else:item=[h,index[h]['digest'],'',['refused','extended']+['']*10,result.stdout.decode()]
                known[h]=item
                print(json.dumps(item,separators=(',',':')),file=record,flush=True)
                if len(known)%100==0:print(len(known),'additional',flush=True)
    assert set(known)==refused
    counts=Counter(q[3][0]for q in known.values())
    print('recovered',counts)
    merged=[]
    for entry in prior:
        h=entry[0];q=known.get(h,entry);r=index[h]
        assert q[1]==r['digest']
        seen=any(float(y)>0 for k,y in r.items()if k.endswith('_calls'))
        merged.append([h,r['program'],r['category'],int(seen),int(h in refused),*q[3],q[2]])
    save(dest/'complete.csv','hash program expected seen extended match reason mul mad add trunc edges n2 n3 n4 n8 depth digest',merged,task)
    print('coverage',len(merged),Counter(q[5]for q in merged),Counter(q[5]for q in merged if q[3]))
    print('rectangles',[(n,sum(bool(q[n])for q in merged),sum(bool(q[n])for q in merged if q[3]))for n in (12,13,14,15)])
if __name__=='__main__':
    task,tag,phase=sys.argv[1:];locations(task)
    {'build':build,'run':run}[phase](task,tag)
