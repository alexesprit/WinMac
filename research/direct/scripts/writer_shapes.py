"""Run the existing captured frequency schedule and independent output auditor."""
from writer_sync import *
from sync_view import windows

def job(task,label):
    variants=['current','srcsrv','ssaBR','infer','optin','msl']
    reverse=label=='reverse'
    cases=u.rows(scores/'counts.csv')
    dims=[tuple(int(q[k]) for k in 'h m k n slice'.split()) for q in cases]
    assert len(dims)==68 and sum(int(q['count']) for q in cases)==2592
    args=dict(work=work,raw=scores)
    dispatch=FunctionType(bench.run.__code__,dict(vars(bench),**args),argdefs=bench.run.__defaults__)
    env=dict(vars(checker),**args)
    for fn in (checker.report,checker.audit):env[fn.__name__]=FunctionType(fn.__code__,env)
    d=scores/label
    if task=='run' and not d.exists():
        if label=='pilot':
            dispatch(label,variants,bench.diag(),7,16,modes=(0,1,5),split=True,chains=(1,3))
        else:
            assert (scores/'pilot/checked.json').is_file()
            dispatch(label,variants,sorted(dims,reverse=reverse),9,24,split=True,reverse=reverse)
    env['audit'](label)
    native=[]
    for h in range(3):
        for name in variants:
            p=work/f'h{h}-{name}.metallib'
            counts=collections.Counter(k for _,k,_ in windows(u.native_path(p).read_bytes()))
            native.append([h,name,*u.identify(p),counts['tg'],counts['rendezvous']])
    u.save(d/'native.csv','h variant main bytes f0 f14 groups wait',native,task)

if __name__=='__main__':
    task,*labels=sys.argv[1:]
    build('audit')
    for k in labels:job(task,k)
