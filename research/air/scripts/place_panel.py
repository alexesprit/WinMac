"""A two-factor change of top-level immutable binding classes on intact programs."""
from loop_panel import *
sys.path.insert(1,str(root/'agx/scripts'))
import mem_fields as mf
home=root/'air/artifacts/placement';out=root/'air/raw/placement'
series={q['hash']:q for q in rows(root/'rt/raw/series.csv')}
pairs={q['hash']:q for q in rows(root/'agx/raw/memory/rt-pairs.csv')}
arms=['msc','direct']
modes=['base','heap','root','both']
def gethash(prefix):
    h,=[i for i in series if i.startswith(prefix)]
    return h
pilot=[gethash(p) for p in ['8c99','776d','d513','d846']]
def library(h,arm,k):
    if k=='stock':return pd.ss.paths(h,arm,'stock')
    return home/h/(arm+'-'+k+'.metallib')
def produce(task,h,arm):
    p=library(h,arm,'stock')
    if task=='run':
        (home/h).mkdir(exist_ok=True,parents=True)
        (out/h).mkdir(exist_ok=True,parents=True)
    y=root/'air/scripts'
    r=subprocess.check_output([y/'py',y/'place_ir.py',task,arm,p,home/h])
    t=json.loads(r)
    for k in ('heap','root'):
        assert t['both'][0].items()>=t[k][0].items() and len(t[k][0])==1
    for k in modes:
        s,equal,f,b=t[k]
        yield [h,arm,k,sha(p),sha(library(h,arm,k)),f,b,equal,
               *[s.get(str(slot),{}).get(op,0) for slot in [0,2] for op in ['bitcast','getelementptr','phi','load']]]
def prepare(task,cohort,hs):
    data=[]
    for h in hs:
        for arm in arms:
            data.extend(produce(task,h,arm))
            print('built',h[:4],arm,*data[-1][8:],flush=True)
    save(out/(cohort+'-ir.csv'),'hash arm tag input lib text bc steady heap_cast heap_gep heap_phi heap_load root_cast root_gep root_phi root_load',data,task)
archive=FunctionType(ac.archive.__code__,dict(vars(ac),logs=out))
def sections(f):return ac.u.info(ac.u.native_path(f).with_suffix('.obj'))
def examine(f,ref):
    m=sections(f);b=m['__GPU_METADATA']
    f0,f1,f3,f14,*_=mf.meta.decode(b)
    items=[mf.entry(b,r) for r in mf.records(b)]
    same=[int(m[k]==ref[k]) for k in ('main','prefix','__GPU_METADATA','relocs')]
    return [*same,len(m['main']),len(m['prefix']),f0,f1,f3,f14,sum(i[0]==5 for i in items),hashlib.sha256(b).hexdigest(),json.dumps(items)]
def capture(task,cohort,hs):
    data=[]
    ir={(r['hash'],r['arm'],r['tag']):r for r in rows(out/(cohort+'-ir.csv'))}
    for h in hs:
        for arm in arms:
            src=library(h,arm,'stock')
            for k in modes:
                p=library(h,arm,k)
                info=ir[h,arm,k]
                assert sha(p)==info['lib'] and sha(src)==info['input']
                result=archive(task,p,series[h]['geometry'].split('x'))
                if k=='base':ref=sections(p)
                props=examine(p,ref)
                if k=='base':props=examine(p,sections(src))
                assert result[4:8]==[props[4],props[6],props[9],props[5]]
                data.append([h,arm,k,sha(p),*result[:4],*result[8:],*props])
                print(h[:4],arm,k,*props[:11],flush=True)
    save(out/(cohort+'-native.csv'),'hash arm tag lib archive simd tg main_hash prefix_hash nrelocs obj same_main same_prefix same_md same_reloc main prefix f0 f1 f3 f14 fives md records',data,task)
cohorts={'pilot':pilot,
         'family':[h for h,v in series.items() if v['family']=='Gather' and h not in pilot],
         'active':[h for h in targets if h not in pilot]}
assert len(cohorts['family'])==6 and len(cohorts['active'])==19
if __name__=='__main__':
    task,cohort,*steps=sys.argv[1:]
    assert task in ('run','audit') and steps
    for step in steps:
        {'build':prepare,'native':capture}[step](task,cohort,cohorts[cohort])
