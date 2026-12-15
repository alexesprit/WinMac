"""Separate the pass choice from round-tripping through the LLVM 14 text printer."""
from corpus_budget import *
def run(task):
    prior0=rows(root/'air/raw/rtcv/native.csv')
    prior={(r['hash'],r['mode']):r for r in prior0}
    data=[]
    for h in lp.targets:
        baseline=lp.source(h,'stock')
        assert sha(baseline)==prior[h,'orig']['lib']
        t=(local/(h+'.ll')).read_text()
        old=root/'air/artifacts/rtcv'/(h+'-early.metallib')
        new=candidate(h,'stock','500')
        assert sha(old)==prior[h,'early']['lib']
        for key,dest,input0,flags,passlist in [('simple',old,t.encode(),[],'function(early-cse)'),
                 ('ssa',new,unwrap(baseline.read_bytes()),['-earlycse-mssa-optimization-cap=500'],'function(early-cse<memssa>)')]:
            p=scope/(h+'-stock')/(key+'-cross.metallib')
            if task=='run' and not p.exists():
                blob=sp.check_output([lp.metal(),*flags,'-passes='+passlist,'-o','-','-'],input=input0)
                p.write_bytes(pack(baseline.read_bytes(),lp.word(blob)))
            a,b=[lp.typed(unwrap(q.read_bytes())) for q in (p,dest)]
            assert a==b,(h,key,'pass change')
            nums=Counter()
            for line in a.splitlines():
                if ' = load ' in line:
                    _,_,_,addr,kind,_=unpack(line)
                    nums[addr]+=1
                    if kind=='ptr':nums['handle']+=1
            z=ac.u.identify(dest);x=ac.u.identify(baseline)
            data.append([h,key,sha(p),sha(dest),int(sha(p)==sha(dest)),sha(a.encode()),nums[1],nums[2],nums['handle'],a.count(' = load '),
                         *z,int(z[0]==x[0])])
            if key=='simple':assert z[0]==prior[h,'early']['native']
    write(extra/'cross.csv','hash mode cross reference identical text device constant pointers loads main bytes f0 f14 same_main',data,task)
    print(Counter((a[1],a[4],a[-1]) for a in data))
    print('load changes vs simple',*[sum(row2[i]-row1[i] for row1,row2 in zip(data[::2],data[1::2])) for i in range(6,10)])
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run(task)
