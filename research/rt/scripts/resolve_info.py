"""Resolve fixtures start with a census, before allocating any GPU resources."""
from whole import *
from collections import Counter,defaultdict
import json
out=root/'rt/raw/resolve'
dest=root/'rt/artifacts/resolve'
for f in (out,dest):f.mkdir(exist_ok=True)
resolves=[h for h,q in rows.items() if q['family']=='Resolve']
class Resolve(Program):
    def slots(self):
        binding={}
        for k,q in self.d.items():
            if q[2:3]!=['dx.op.annotateHandle']:continue
            _,_,name,op,*args=self.d[q[-2]]
            kind,ty=self.lit(q[-1]);idx=args[0]
            if name=='dx.op.createHandleFromBinding':
                binding[k]=('fixed',self.lit(args[1]),kind,ty,None)
            else:
                assert name=='dx.op.createHandleFromHeap'
                sampler,nonuniform=map(self.lit,args[1:])
                try:i=self.addr(idx)
                except (ValueError,IndexError,KeyError,TypeError):i=None
                binding[k]=('sampler' if sampler else 'heap',i,kind,ty,idx)
        return binding
    def callcount(self):return Counter(q[2].split('.')[2] for q in self.d.values() if q[1]=='call')
    def census(self):
        profile=rows[self.h]
        stats=self.callcount();back=sum(int(t[1:])<=int(b[1:]) for b,q in self.br.items() for t in q[1:] if t.startswith('b'))
        table=self.slots()
        dyn=Counter((m,kind,ty) for m,i,kind,ty,expr in table.values() if i is None)
        static=set((m,i) for m,i,kind,ty,expr in table.values() if i is not None)
        resources=Counter((m,k) for m,i,k,t,e in table.values())
        kinds=Counter(q[1] for k,q in self.d.items() if k.startswith('v'))
        line=[self.h,profile['profile_ms'],profile['mode'],profile['geometry'],len(self.d),len(self.br),back,len(static),sum(dyn.values()),len(dyn)]
        line.extend(stats[name] for name in ops)
        line.extend([str(dict(dyn)),str(dict(resources)),str(dict(kinds)),str(dict(stats))])
        return line
ops='rawBufferLoad bufferLoad textureLoad textureStore bufferStore sampleLevel sampleGrad atomicBinOp waveReadLaneFirst waveActiveBallot barrier'.split()
def census():
    target=out/'inventory.csv'
    with target.open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash ms mode layout values blocks back slots dynamic variants'.split()+ops+['dyn','resources','kinds','calls'])
        for h in sorted(resolves,key=lambda h:(direct/(h+'.ssa')).stat().st_size):w.writerow(Resolve(h).census())
def inspect(h):
    p=Resolve(h)
    table=p.slots()
    uses=defaultdict(list)
    for k,q in p.d.items():
        if q[1]=='call':
            for arg in q[4:]:
                if arg in table:uses[arg].append((k,q[2][6:],p.at[k]))
    with (out/(h+'-slots.csv')).open('w') as file:
        w=csv.writer(file);w.writerow('key block origin slot kind prop index users'.split())
        for k,t in table.items():w.writerow([k,p.at[k],*t,' '.join('/'.join(u) for u in uses[k])])
    print(h,p.census()[:10],p.callcount())
def identify(prefix):
    h,=[h for h in resolves if h.startswith(prefix)]
    return h
if __name__=='__main__':
    if 'census' in sys.argv:census()
    for prefix in sys.argv[1:]:
        if prefix!='census':inspect(identify(prefix))
