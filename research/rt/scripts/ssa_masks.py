"""Use WinMac's live symbolic values and folded edges, before either serializer."""
from resolve_info import *
import time
from collections import deque
dest=root/'rt/artifacts/ssa-mask'
out=root/'rt/raw/ssa-mask'
for folder in (dest,out):folder.mkdir(exist_ok=True)
class GraphSSA(Resolve):
    def __init__(self,h=None,code=None):
        if code is None:super().__init__(h)
        else:
            self.h=None
            self.code=code;self.d={};self.at={};self.br={}
            b='head'
            for line in code.splitlines():
                k,*q=line.split()
                if k=='block':b=q[0]
                elif k in ('br','cond','ret'):self.br[b]=[k,*q]
                elif k[0] in 'cvg' and k[1:].isdigit():
                    if k in self.d:raise ValueError('duplicate definition')
                    self.d[k]=q;self.at[k]=b
        self.use=defaultdict(set);self.pred=defaultdict(set)
        self.body={b:[] for b in self.br}
        self.header=self.code.splitlines()[0]
        for k,instr in self.d.items():
            if k.startswith('v'):
                self.body[self.at[k]].append(k)
                for value in instr[2:]:
                    if value[0]=='v' and value[1:].isdigit():self.use[value].add(k)
        for b,line in self.br.items():
            for target in line[1:]:
                if target.startswith('b'):self.pred[target].add(b)
                else:self.use[target].add(b)
        self.ann=self.slots()
    def edges(self,b):
        return [v for v in self.br[b][1:] if v[0]=='b']
    def phi(self,x):
        t=self.d[x];assert t[1]=='phi'
        r=dict(zip(t[3::2],t[2::2]))
        assert len(r)*2==len(t)-2
        return r
    def is_or(self,k):
        q=self.d[k]
        return q[:3]==['i32','call','dx.op.waveActiveBit.i32'] and len(q)==6 and self.lit(q[3])==120 and self.lit(q[5])==1
    def orsites(self):
        for k in self.d:
            if self.is_or(k) and self.use[k]:yield k
    def shape(self,k):
        phis=[u for u in self.use[k] if self.d.get(u,[])[:2]==['i32','phi']]
        if len(phis)!=1:return []
        h=self.at[phis[0]]
        names=[self.d[z][1] for z in self.body[h]]
        n=names.count('phi')
        return [h,n,' '.join(names[n:])]
def census(keys):
    n=0
    with (out/'shapes.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('program site uses header phis shape'.split())
        for h in keys:
            g=GraphSSA(h);n+=1
            for k in g.orsites():w.writerow([h,k,len(g.use[k]),*g.shape(k)])
            if n%16==0:print(n,flush=True)
def summary():
    records=list(csv.DictReader((out/'shapes.csv').open()))
    print('sites',len(records),'programs',len({z['program'] for z in records}))
    print(Counter((z['uses'],z['phis'],z['shape']) for z in records).most_common(6))
if __name__=='__main__':
    if 'scan' in sys.argv:census(rows)
    summary()
