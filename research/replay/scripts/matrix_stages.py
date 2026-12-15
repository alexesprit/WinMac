"""Record only arithmetic inventory for active graphics programs, never emit a shader."""
from matrix_geometry import *
import matrix_missing as inventory
def stage_build(task,tag):
    # Only this temporary copy accepts graphics and writes an inventory header.
    with tempfile.TemporaryDirectory(dir=data)as tmp:
        wd=Path(tmp)/'tree'
        shutil.copytree(tree,wd,ignore=shutil.ignore_patterns('target','*.dxil','*.metal'))
        def edit(p,a,b):
            f=wd/'crates/winmac-shader'/p
            f.write_text(once(f.read_text(),a,b))
        edit('src/emit/shader.rs','''            assert!(self.mesh.is_none() && self.gs.is_none() && !self.pixel);
            return self.m.study_export(self.threads.unwrap(), self.lds_dwords, ud_size);''',
            '''            return self.m.study_export(self.threads.unwrap_or([0,0,0]), self.lds_dwords, ud_size);''')
        edit('src/emit/bitcode/study_export.rs','"compute {x}', '"inventory {x}')
        edit('examples/vote_emit.rs','starts_with(b"compute ")','starts_with(b"inventory ")')
        original=inventory.tree
        try:
            inventory.tree=wd
            return inventory.build(task,tag)
        finally:inventory.tree=original
def candidates(task,dest):
    work={r['hash']:r for r in rows(reports/'work.csv')}
    marks={h:[0,0,0,float(r['touch'])]for h,r in work.items()}
    stages={'pixel':'Ps','vertex':'Vs','mesh':'Ms','compute':'Cs'}
    for i,c in enumerate('ABC'):
        for r in rows(abc/(c+'profile-events.csv')):
            if 1500<=int(r['frame'])<2700:
                assert stages[r['stage']]==work[r['hash']]['stage']
                marks[r['hash']][i]+=int(r['count'])
    ops=defaultdict(Counter)
    with (reports/'census.csv').open()as f:
        for h,s,w,op,n in csv.reader(f):
            if any(marks[h])and s!='Cs':ops[h][op]=int(n)
    table=[];headers='hash stage a b c exterior pk16mul pk16mad mixed16 products16 products32 sha'
    for h,x in sorted(marks.items()):
        s=work[h]['stage']
        if not any(x)or s=='Cs':continue
        counts=ops[h]
        assert counts
        def count(dtype):
            return sum((2 if op.startswith('v_pk_')else 1)*n for op,n in counts.items()
                       if op.startswith('v_') and op.endswith('_'+dtype) and re.search('mul|fma|fmac|mac|mad',op))
        table.append([h,s,*x,counts['v_pk_mul_f16'],counts['v_pk_fma_f16'],
            counts['v_fma_mixlo_f16']+counts['v_fma_mixhi_f16'],count('f16'),count('f32'),
            sha(reports/'containers'/(h+'.cdxil'))])
    save(dest/'graphics.csv',headers,table,task)
    return sorted(rows(dest/'graphics.csv'),key=lambda r:(-int(r['pk16mul']),-int(r['products16']),-int(r['products32'])))
def analyze_stage(exe,r,wd):
    h=r['hash']
    source=reports/'containers'/(h+'.cdxil')
    assert sha(source)==r['sha']
    f=Path(wd)/(h+'.ssa')
    env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
    p=sp.run([exe,source],env=dict(env,STUDY_SSA=str(f),STUDY_VOTES='2',STUDY_DEMAND='1',
        STUDY_LDS='off',STUDY_SCOPE='off',STUDY_READERS='off'),capture_output=True,timeout=60)
    blob=source.read_bytes()
    names=set(re.findall(rb'(?:VS|MS|PS)_[a-zA-Z0-9_.$]+?_Wrapped',blob))
    name=next(iter(names)).decode()[:-8] if len(names)==1 else ''
    if f.exists():
        assert p.returncode==0
        s=f.read_text()
        assert s.startswith('inventory ')
        digest=sha(f);f.unlink()
        if int(r['pk16mul']):
            assign('run',exe.parent/(h+'.inv'),s)
        return [h,r['sha'],digest,name,scan.analyze(s)[0],evaluate(s),'']
    return [h,r['sha'],'',name,'refused',['']*16,p.stderr.decode()]
def stage_run(task,tag,stage):
    exe,dest=stage_build(task,tag)
    table=candidates(task,dest)
    if stage=='build':return
    known={};final=dest/'graphs.jsonl'
    if final.exists():
        for line in final.read_text().splitlines():
            q=json.loads(line);assert q[0]not in known
            known[q[0]]=q
    if task=='run' and len(known)<len(table):
        with tempfile.TemporaryDirectory(dir=data/tag)as tmp,final.open('a')as log:
            for i,r in enumerate(table):
                if r['hash']in known:continue
                q=analyze_stage(exe,r,tmp)
                known[q[0]]=q
                print(json.dumps(q),file=log,flush=True)
                if (i+1)%50==0:gc.collect();print(i+1,len(table),flush=True)
                if stage=='pilot'and len(known)==8:break
    if stage=='pilot':
        for x in list(known.values())[:8]:print(x[0][:4],x[3],x[4],x[5][:6],x[-1][100:218])
        return
    assert len(known)==len(table)
    out=[]
    for r in table:
        h=r['hash'];q=known[h]
        assert q[1]==r['sha']
        if q[2] and int(r['pk16mul']):assert sha(exe.parent/(h+'.inv'))==q[2]
        out.append([h,r['stage'],q[3],q[4],*q[5],q[2]])
    save(dest/'metrics.csv','hash stage program match blocks muls common outer4 outer8 longest phi_inputs k4 share4 plane4 k8 share8 plane8 k16 share16 plane16 digest',out,task)
    for kind in ('Ps','Ms','Vs'):
        subset=[q for q in out if q[1]==kind]
        print(kind,len(subset),Counter(q[3]for q in subset),[sum(int(q[j]or 0)>0 for q in subset)for j in [7,8,13,16,19]])
if __name__=='__main__':
    task,tag,stage=sys.argv[1:];locations(task);stage_run(task,tag,stage)
