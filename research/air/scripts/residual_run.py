"""Route the four paired variants through the unmodified local guarded replay binary."""
from residual_matrix import *
import plistlib, tempfile
from fc_archive import pg
from collections import Counter
from statistics import median
def paths():
    return {'dxil':runner.libs['dxil'],**{group+'_'+k:panel/(group+'-'+k+'.metallib')
            for group in cases for k in ['original','native','repacked']}}
def run_case(task,name,case,n,libs,reverse):
    d=panel/name/case
    report=raw/name/case
    for folder in (d,report):
        if task=='run':folder.mkdir(parents=True,exist_ok=True)
    fixture=runner.fixtures(case)
    order=list(libs)
    if reverse:order=order[::-1]
    archive=d/'preset'
    cmd=[runner.exe,'compare-dxil',fixture,str(n),report/'output']
    env=dict(WINMAC_REPLAY_MIXED='1',STUDY_PANEL=','.join(order),STUDY_PRESET=str(archive))
    inputs={}
    for label,p in libs.items():
        q=d/(label+'.metallib')
        assign(task,q,p.read_bytes())
        env['GUARDED_'+label]=str(q);inputs[label]=sha(p)
    config=dict(exe=sha(runner.exe),cmd=list(map(str,cmd)),env=env,fixture=sha(fixture),inputs=inputs)
    dest=report/'output'
    if task=='run' and not (report/'meta.json').exists():
        assert not dest.exists()
        ambient={k:v for k,v in os.environ.items()if not k.startswith(('MTL_','WINMAC_','STUDY_','GUARDED_'))}
        with tempfile.TemporaryDirectory(dir='/private/tmp') as temp,(report/'run.log').open('x')as f:
            staging=Path(temp)/'replay'
            r=sp.run([*cmd[:-1],staging],env={**ambient,**env},stdout=f,stderr=f,timeout=180)
            if staging.is_dir():shutil.copytree(staging,dest)
        assign(task,report/'exit.txt',str(r.returncode))
        if not (dest/'report.json').exists():print((report/'run.log').read_text()[-850:]);r.check_returncode()
        assign(task,report/'meta.json',json.dumps(config,indent=2))
    assign('audit',report/'meta.json',json.dumps(config,indent=2))
    trace=(report/'run.log').read_text()
    assert trace.count('binding check narrow')==len(order)-1 and 'binding check broad' not in trace
    original=plistlib.loads(fixture.read_bytes())
    edge=case.startswith('edge-')
    info=json.loads((dest/'report.json').read_text())
    assert info['device']=='Apple M5 Pro'and info['synthetic']and set(info['runs'])==set(libs)
    if not edge:assert (report/'exit.txt').read_text()=='0' and info['match']
    ref=(dest/'dxil.bin').read_bytes();init=original['initial']
    if not edge:assert ref==original['expected']
    details=[];times={};total=0
    for label in order:
        mode=info['runs'][label]
        runs=[t*1000 for t in mode['samples_ms']]
        assert len(runs)==n and min(runs)>0
        assert mode['diff']['guards_intact'] and mode['stable']
        path=dest/(label+'.bin');v=path.read_bytes()
        assert len(v)==len(init) and v[:112]==init[:112] and v[-16:]==init[-16:]
        diff=sum(a!=b for a,b in zip(memoryview(v).cast('H'),memoryview(ref).cast('H'),strict=True))
        total+=diff;times[label]=runs
        actual=Path(env['GUARDED_'+label]+'.archive')
        details.append([case,label,n,median(runs),diff,sha(path),sha(actual),sha(dest/'report.json')])
    save(report/'results.csv','case mode n median diff digest archive report',details,task)
    print(name,case,len(order),total,'differences',flush=True)
    return details,times
def blocks(task,name,ids,n,libs):
    checks=[];effects=[]
    for case in ids:
        summary,times=run_case(task,name,case,n,libs,name.endswith('back'))
        checks+=summary
        for group in cases:
            labels=[group+'_'+suffix for suffix in ['original','repacked','native']]
            if not set(labels)<=set(libs):continue
            for a,b in [(0,1),(1,2),(0,2)]:
                left,right=[times[labels[j]]for j in [a,b]]
                paired=[100*(y/x-1)for x,y in zip(left,right,strict=True)]
                effects.append([case,group,labels[a],labels[b],n,median(left),median(right),median(paired),sum(v<0 for v in paired)])
    if effects:save(raw/name/'effects.csv','case group before after n base_us candidate_us paired wins',effects,task)
    save(raw/name/'words.csv','case mode n median diff digest archive report',checks,task)
    print('checked',len(checks),'arrays',sum(row[4]for row in checks),'different',flush=True)
    return checks
def native(task,name,case,libs):
    d=panel/name/case;dest=raw/name/case
    images={k:d/(k+'.metallib')for k in libs}
    files=[q.with_suffix('.metallib.archive')for q in images.values()]
    f=dest/'extract.log'
    if task=='run'and not f.exists():assign(task,f,sp.check_output([root/'agx/scripts/extract',*files]))
    table=[]
    for label,q in images.items():
        sections=pg.sections(q)
        reference=pg.sections(images[label.split('_')[0]+'_original'])if '_'in label else sections
        flags=[int(sections[k]==reference[k])for k in ['main','prefix','__GPU_METADATA','relocs']]
        table.append([label,len(sections['main']),len(sections['prefix']),*flags,hashlib.sha256(sections['main']).hexdigest()])
        print(*table[-1][:7])
    save(dest/'native.csv','name main prefix same_main same_pre same_md same_rel hash',table,task)
if __name__=='__main__':
    task,phase=sys.argv[1:]
    assert task in ('audit','run')
    setup('audit')
    if task=='run':held=view_combo.lock()
    if phase=='smoke':ids=['layout-64-128-128','edge-inf','edge-nan'];n=5
    elif phase=='edge':ids=guarded_edge.make();n=4
    else:
        assert phase in ('forward','back')
        ids=runner.cases[:6]
        if phase=='back':ids=ids[::-1]
        n=39
    checks=blocks(task,phase,ids,n,paths())
    if phase!='edge':native(task,phase,ids[0],paths())
