"""Retain the PR58 and PR68/71 runner's raw reports, including extra-arm failures."""
from writer_suite import *
from statistics import median
rep=lab/'replay'
standard='layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8'.split()
edges=['layout-edge-'+s for s in ['add','initial','multiply','random','zero']]
lights='full center scattered multi corner edge'.split()
def submit(task,tag,name,reverse,n,inputs=None):
    d=raw/tag;path=out/tag
    mat=name=='mat'
    tool=rep/('artifacts/run_scoped.py' if mat else 'scripts/run.py')
    args=inputs or [out/'from-ssa'/(name+suffix+'.metallib') for suffix in ('-old','')]
    cases=standard+['wide-80-264-72']+edges if mat else lights
    if reverse:args=args[::-1];cases=cases[::-1]
    dest=[path/'first.metallib',path/'second.metallib']
    if mat:
        args.append(base/'gemm.metallib')
        dest.append(path/'msl-control.metallib')
    if task=='run' and not d.exists():
        path.mkdir(exist_ok=True)
        for p,q in zip(args,dest):shutil.copyfile(p,q)
        env={k:v for k,v in os.environ.items() if k!='STUDY_DIRECT'}
        if mat:env['STUDY_DIRECT']=str(dest[-1])
        argv=[sys.executable,tool,d,*[q.with_suffix('') for q in dest[:2]],str(n),*cases]
        with (raw/(tag+'.log.bench')).open('w') as f:
            subprocess.run(argv,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    for p,q in zip(args,dest):assert sha(p)==sha(q)
    return read(task,tag,mat)
def read(task,tag,mat):
    d=raw/tag
    meta=json.loads((d/'manifest.json').read_text())
    _,dst,first,second,n,*cases=meta['argv']
    assert dst==str(d)
    for s in (first,second):assert meta['libs'][s]==sha(Path(s+'.metallib'))
    scoped=meta['direct'] is not None
    assert meta['tool']==sha(rep/'artifacts'/('scope-tool' if scoped else 'tool')/'target/frame-replay')
    if scoped:assert meta['direct']==sha(base/'gemm.metallib')
    rows=[]
    for case in cases:
        p=d/case;report=p/'report.json'
        r=json.loads(report.read_text())
        a='dxil' if mat else 'original';b='candidate'
        x,y=r['runs'][a],r['runs'][b]
        first=p/(a+'.bin');second=p/(b+'.bin')
        same=first.read_bytes()==second.read_bytes()
        assert r['synthetic'] and same
        if mat:
            diff=y['vs_dxil']
            assert x['stable'] and y['stable'] and all(w['guards_intact'] for w in [x['diff'],y['diff'],diff])
            assert not diff['changed'] and not diff['max_abs'] and not diff['rmse']
            count,nonfinite,changed=diff['elements'],diff['nonfinite'],x['diff']['changed']
        else:
            assert r['match'] and r['bounded_match'] and r['second_word_match'] and r['hair']
            assert r['active_lights']==1+int(case=='multi') and not x['changed'] and not y['changed']
            assert sha(first)==sha(rep/'raw/ssalightA'/case/'original.bin')
            count,nonfinite,changed=r['allocated_tiles'],0,0
        times=[]
        for rec in [x,y]:
            ts=rec['samples_ms']
            assert len(ts)==int(n) and min(ts)>0
            assert abs(median(ts)-rec['gpu_median_ms'])<1e-9
            times.append(round(1000*median(ts),4))
        rows.append([tag,case,n,*times,count,nonfinite,int(same),int(r['match']),changed,sha(first),sha(report)])
    u.save(raw/(tag+'-pairs.csv'),'tag case runs first_us second_us elements_or_tiles nonfinite equal overall changed_vs_oracle payload report',rows,task)
    print(tag,len(rows),'pairs',sum(r[8] for r in rows),'overall',[v[3:5] for v in rows[:3]],flush=True)
    return rows
if __name__=='__main__':
    task,*keys=sys.argv[1:]
    for k in keys:
        if k=='earlier':
            for name in ('mat-slots2','mat-preserve2','hair-targets2','hair-targets2-back','hair-direct-formal2'):
                read(task,name,name.startswith('mat'))
        elif k in ('mat','hair'):
            for rev in (0,1):
                submit(task,'fresh-'+k+'-'+str(rev),k,rev,60 if k=='mat' else 104)
        else:raise ValueError(k)
