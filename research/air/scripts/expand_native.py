"""Compare expansion, stable native sections and grouped read windows across the active programs."""
from expand_build import *
def info(p):return ac.u.info(ac.u.native_path(p).with_suffix('.obj'))
def capture(task,modes):
    data=[]
    for h in targets:
        for arm in routes:
            x=info(file(h,arm,'orig'))
            tmp=[]
            for mode in modes:
                p=file(h,arm,mode)
                reuse=h==first and arm=='stock' and mode in hints
                fn=FunctionType(ac.archive.__code__,dict(vars(ac),logs=logmark if reuse else log))
                z=fn('audit' if reuse else task,p,['32','1','1'])
                y=info(p)
                same=[int(x[k]==y[k]) for k in ['main','prefix','__GPU_METADATA','relocs']]
                tmp.append([h,arm,mode,int(reuse),sha(p),*z,*same,len(y['main'])-len(x['main'])])
                print(h[:4],arm,mode,*same,tmp[-1][-1],flush=True)
            data+=tmp
    save(log/f"native-{'-'.join(modes)}.csv",'hash arm hint reused library archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj same_main same_prefix same_md same_reloc delta',data,task)
def size(x):return (x[4]>>5&3)+1
def candidates(b,n=4):
    sections=spans(b)
    candidate={}
    for j,(start,end) in enumerate(sections):
        parts=sites(b,start,end)
        if [size(x) for _,x in parts]==[4,1]*n:candidate[j]=parts
    return sections,candidate
def compare(task):
    data=[]
    plan=rows(log/'plan.csv')
    for h in targets:
        for arm in routes:
            groups=[d for d in plan if d['hash']==h and d['arm']==arm]
            b=info(file(h,arm,'orig'))['main']
            spans0,windows=candidates(b)
            assert len(windows)==len(groups)
            for tag in ['orig','once','quad']:
                other=info(file(h,arm,tag))['main']
                v=spans(other)
                assert len(v)==len(spans0)
                for j,sequence in windows.items():
                    s,e=v[j]
                    y=sites(other,s,e)
                    w=[size(x) for pc,x in y]
                    lo=sorted({x[1]&252 for pc,x in y})
                    data.append([h,arm,groups[0]['source'],tag,j,s,e,e-s,len(y),json.dumps(w),json.dumps(lo),
                                 int(w==[4,1]*hints.get(tag,4)),int({x[1]&252 for pc,x in sequence}==set(lo)),
                                 ' '.join(x.hex() for pc,x in y)])
    save(log/'spans.csv','hash arm source tag ordinal start end length count widths bases expected stable records',data,task)
    print(Counter((r[3],r[-3],r[-2]) for r in data))
if __name__=='__main__':
    task,stage,*modes=sys.argv[1:]
    if stage=='native':capture(task,modes)
    elif stage=='compare':compare(task)
    else:raise ValueError(stage)
