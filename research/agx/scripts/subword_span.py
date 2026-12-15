"""Exercise distinct contexts and slot bits with paired known encodings."""
from subword_cross import *
def proposals():
    pilot={tuple(a[:3]) for a in control('pilot')}
    both={a[:3] for a in tests('pilot')}
    todo={}
    for c,table in dataset()[0].items():
        if c<250:continue
        for hi in range(1,c-248):
            # Limit redundant context coverage while retaining all high positions.
            for lo in sorted(set(range(min(hi,18)))|{hi-j for j in [1,2,4,7,8,14,21,28,35,42,63,70,77,91,119,126] if hi>=j}):
                args=(c,lo,hi)
                if args in pilot|both:continue
                ok=options(*args)
                if len(ok)!=2:continue
                features=set()
                for s in 'wr':
                    features.add((s,'pair','+'.join(ok[s])))
                    for v in (lo,hi):
                        t,k,i=table[s,v]
                        features.add((t,'key',k))
                        for b in range((lo^hi).bit_length()):
                            if ((lo^hi)>>b)&1:features.add((t,'bit',b))
                todo[args]=features
    # Greedy set cover. Each selected pair must add a previously untested feature.
    done=set();out=[]
    while True:
        best=max(todo,key=lambda x:len(todo[x]-done))
        if not todo[best]-done:break
        out.append((best,todo[best]-done))
        done|=todo.pop(best)
    return out
def coverage(mode):
    output=proposals()
    seen=set().union(*(features for pair,features in output))
    print(len(output),'triplets',Counter((t,s) for t,s,k in seen),flush=True)
    save(sub/'coverage.csv','count lo hi new',[[*pair,json.dumps(sorted(f))] for pair,f in output],mode)
    return [spec for (c,lo,hi),f in output for spec in ((c,lo,hi,k) for k in ('w','r','wr'))]
def experiment(mode):
    program=coverage(mode)
    record(mode,'extended',lambda _:program)
    for q in rows(sub/'cross-extended.csv'):
        assert q['errors']=='0' and int(q['changed'])==(0 if q['op']=='wr' else 64)
if __name__=='__main__':
    if sys.argv[1]=='plan':coverage('run')
    else:experiment(sys.argv[1])
