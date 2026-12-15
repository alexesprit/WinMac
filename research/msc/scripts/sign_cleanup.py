"""Does applying the post-edit cleanup to early-selected code reconcile the native result?"""
from sign_routes import *
from view_build import emit_apple
# Pilot, first independent program and first metadata mismatch on direct AIR.
def sample():
    mismatch=[h for h in lp.targets if any(r['stage']=='direct' and r['same_md']=='0' for r in rows(logs/(stem(h,'off')+'-native.csv')))]
    return list(dict.fromkeys([*lp.targets[:2],mismatch[0]]))
def reference(h,s,b):return library(h,s,b),air_edit(h,s,b)
def output(h,s,b):return art/(stem(h,b)+'-'+s+'-second.metallib')
def typed(task,h,s,b):
    p,q=reference(h,s,b)
    key=stem(h,b);d=output(h,s,b)
    if s=='msc':
        old=p.read_bytes()
        text=lp.typed(lp.unwrap(old))
        assert combo.Proof(text).body==combo.Proof((art/(key+'-typed.original.ll')).read_text()).body
        emit_apple(task,old,text,d,logs)
    else:
        ll=art/(key+'-rt-final.ll')
        text=ll.read_text()
        y=root/'air/scripts'
        sp.run([y/'py',y/'view_direct.py',task,p,ll,ll,d],check=True)
    early=detail(text);late=detail(q.with_suffix('.ll').read_text())
    out=detail(d.with_suffix('.ll').read_text())
    assert early[:6]==late[:6]==out[:6]
    print(h[:4],s,b,early[6:],out[6:],late[6:],flush=True)
    return [h,s,b,sha(p),sha(q),sha(d),*early[6:],*out[6:],*late[6:]]
def native(task,h,s,b):
    p,q=reference(h,s,b);d=output(h,s,b)
    fn=FunctionType(lp.ac.archive.__code__,dict(vars(lp.ac),logs=logs))
    meta=fn(task,d,['32','1','1'])
    early,late,out=[combo.ed.info(x) for x in (p,q,d)]
    cmp=[int(out[k]==v[k]) for v in (early,late) for k in ('main','prefix','__GPU_METADATA','relocs')]
    print(h[:4],s,b,cmp,len(out['main'])-len(late['main']),flush=True)
    return [h,s,b,*meta,*cmp,len(out['main'])-len(late['main'])]
def deltas(task):
    records=[]
    for h in lp.targets:
        for s in compilers:
            for b in ('off','all'):
                a,l=[combo.ed.info(f) for f in reference(h,s,b)]
                for key in ('main','prefix'):
                    x,y=a[key],l[key]
                    # Descriptive byte agreement only. Never infer instruction counts.
                    n=min(len(x),len(y))
                    mismatch=sum(u!=v for u,v in zip(x,y))
                    back=sum(u!=v for u,v in zip(reversed(x),reversed(y)))
                    first=next((i for i in range(n) if x[i]!=y[i]),n)
                    last=next((i for i in range(1,n+1)if x[-i]!=y[-i]),n+1)-1
                    records.append([h,s,b,key,len(x),len(y),mismatch,back,first,last,sha(x),sha(y)])
    write(logs/'component-deltas.csv','hash stage prefix component early late front_differences back_differences common_start common_end hash_early hash_late',records,task)
    for stage in compilers:
        for key in ['main','prefix']:
            data=[r for r in records if r[1]==stage and r[3]==key]
            print(stage,key,len(data),Counter(r[4]-r[5] for r in data).most_common(5),
                  'diff bytes',min(r[6]for r in data),combo.median(r[6]for r in data),max(r[6]for r in data))
if __name__=='__main__':
    task,action=sys.argv[1:];assert task in ('run','audit')
    if action=='delta':deltas(task)
    else:
        assert action in ('build','native')
        if task=='run' and action=='native':held=combo.lock()
        name='hash stage prefix '
        if action=='build':
            fn=typed;name+='early late cleaned early_cond early_load early_store clean_cond clean_load clean_store late_cond late_load late_store'
        else:
            fn=native;name+='archive simd tg main bytes f0 f14 pre prehash relocs obj early_main early_pre early_md early_rel late_main late_pre late_md late_rel delta'
        write(logs/('second-'+action+'.csv'),name, [fn(task,h,s,b)for h in sample()for s in compilers for b in ('off','all')],task)
