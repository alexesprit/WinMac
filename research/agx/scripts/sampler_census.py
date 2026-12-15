"""Predict external read-sampler references from actual WinMac AIR. Never dispatch here."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(1,str(root/'air/scripts'))
from corpus_roots import *
import json
cs=root/'agx/artifacts/library/census';logs=root/'agx/raw/library/census'
for folder in (cs,logs):folder.mkdir(exist_ok=True)
capture=FunctionType(lp.ac.archive.__code__,dict(vars(lp.ac),logs=logs))
def plan(task):
    source=rows(record/'libraries.csv')
    assert len(source)==770
    table={};prior={}
    by=[(local/(q['hash']+'.metallib'),q['library']) for q in source]
    for q in source:
        if q['source']!='MSC':by.append((root/q['source'],q['library']))
    for f,k in by:
        if lp.ac.u.native_path(f).with_suffix('.obj').is_file():
            assert sha(f)==k
            prior.setdefault(k,f)
    metrics={j['hash']:j['text'] for j in rows(record/'texts.csv')}
    data=[]
    for q in source:
        h=q['hash'];k=q['library']
        original=local/(h+'.metallib')
        assert sha(original)==k
        f=prior.get(k) or table.setdefault(k,cs/(h+'.metallib'))
        if task=='run' and not f.exists():shutil.copyfile(original,f)
        assert sha(f)==k
        p=local/(h+'.ll');assert sha(p)==metrics[h]
        t=p.read_text()
        x=t[:t.index('\n}\n',t.index('\ndefine void @main('))]
        assert '@__air_sampler_state' not in t and '!"air.sampler"' not in t
        dyn=x.count(' = load %struct._sampler_t addrspace(2)*,')
        nr=[x.count('@air.read_texture_'+a+'.') for a in ['2d','2d_array','3d','buffer_1d']]
        calls=[x.count('@air.'+name) for name in ['sample_texture_','sample_compare_depth_','gather_texture_']]
        pred=int(bool(sum(nr[:3]) and sum(calls)))
        data.append([h,k,str(f.relative_to(root)),int(k in prior),dyn,*nr,*calls,pred])
    write(logs/'plan.csv','hash lib path reuse loads d2 array d3 buffer sample compare gather prediction',data,task)
    print('plan',len(data),len(prior),len(table),Counter((v[3],v[-1]) for v in data))
    print('loads vs uses',Counter((bool(v[4]),bool(sum(v[9:12]))) for v in data))
def dims(task):
    targets=[q['hash'] for q in rows(logs/'plan.csv') if not int(q['reuse']) and Path(q['path']).stem==q['hash']]
    data=[]
    for i in range(0,len(targets),20):
        group=targets[i:i+20]
        missing=[local/(h+'.dxil') for h in group if not (local/(h+'.dxil.dis')).exists()]
        if task=='run' and missing:
            sp.run([root/'msc/artifacts/dump',*missing],env=dict(os.environ,DXC_LIB=str(d3d/'libdxcompiler.dylib')),check=True)
        for h in group:
            dis=local/(h+'.dxil.dis')
            shape=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dis.read_text()).groups()
            data.append([h,sha(dis),*shape])
    write(logs/'dims.csv','hash dis x y z',data,task)
    print('new',len(data),Counter(tuple(q[-3:]) for q in data))
def native(task):
    plan0=rows(logs/'plan.csv')
    by={q['hash']:q for q in rows(logs/'dims.csv')}
    native0=[];seen=set();failed=[]
    for index,q in enumerate(plan0):
        f=root/q['path']
        assert sha(f)==q['lib']
        if int(q['reuse']) or f in seen:continue
        seen.add(f)
        shape=by[f.stem]
        refusal=logs/('census-'+f.stem+'.refusal')
        try:
            if refusal.exists():failed.append([q['hash'],sha(refusal)]);continue
            r=capture(task,f,[shape[k] for k in 'xyz'])
            native0.append([q['hash'],q['lib'],*r])
        except sp.CalledProcessError:
            assert refusal.exists()
            failed.append([q['hash'],sha(refusal)])
        if len(seen)%25==0:print(index,len(seen),len(failed),flush=True)
    write(logs/'new.csv','hash lib archive simd tg main bytes f0 f14 pre hashpre relocs obj',native0,task)
    write(logs/'refusals.csv','hash log',failed,task)
    print('added',len(native0),'refused',len(failed))
if __name__=='__main__':
    guard=lock()
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:globals()[step](task)
