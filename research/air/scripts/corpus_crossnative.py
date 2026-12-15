"""Check for native differences hidden by the typed IR printer. No new dispatch."""
from corpus_budget import *
def run(task):
    data=[]
    cap=FunctionType(ac.archive.__code__,dict(vars(ac),logs=extra))
    for r in rows(extra/'cross.csv'):
        h,key=r['hash'],r['mode']
        inp=(root/'air/artifacts/rtcv'/(h+'-early.metallib')) if key=='simple' else candidate(h,'stock','500')
        p=scope/(h+'-stock')/(key+'-cross.metallib')
        assert sha(inp)==r['reference'] and sha(p)==r['cross']
        a,b=map(lambda f:unwrap(f.read_bytes()),(p,inp))
        z=cap(task,p,['32','1','1'])
        q,d=[ac.u.info(ac.u.native_path(f).with_suffix('.obj')) for f in (p,inp)]
        same=[int(q[k]==d[k]) for k in ('main','prefix','__GPU_METADATA','relocs','__TEXT','obj')]
        data.append([h,key,len(a),len(b),sha(a),sha(b),int(a==b),*z,*same])
        print(h[:5],key,len(a)-len(b),*same,flush=True)
    write(extra/'cross-native.csv','hash mode size previous bc ref identical archive simd tg main bytes f0 f14 prefix hashpre relocs obj same_main same_pre same_md same_reloc same_text same_object',data,task)
    print(Counter((r[1],r[6],*r[-6:]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run(task)
