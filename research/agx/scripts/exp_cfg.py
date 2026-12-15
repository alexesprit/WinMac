"""Label and validate AIR CFGs independently of candidate native backward spans."""
from exp_one import *
from collections import defaultdict
class Graph:
    def __init__(self,s):
        self.blocks={};self.at={};self.br={};self.pred=defaultdict(set)
        self.lines=s.splitlines()
        a,=[i for i,l in enumerate(self.lines) if l.startswith('define void @main(')]
        top=self.lines[a]
        formals=re.findall(r'%(\d+)\b',top)
        first=str(1+max(map(int,formals)))
        self.entry=b=first;self.blocks[b]=[]
        decl={}
        for i in range(a+1,len(self.lines)):
            l=self.lines[i]
            if l=='}':break
            f=re.match(r'^([.\w-]+):\s*; preds = (.*)$',l)
            if f:
                b=f[1]
                assert b not in self.blocks
                self.blocks[b]=[]
                decl[b]=set(re.findall(r'%([.\w-]+)',f[2]))
                continue
            if not l.strip():continue
            assert l.startswith('  ') and b not in self.br,l
            self.blocks[b].append(i)
            self.at[i+1]=b
            if l.startswith('  br '):
                self.br[b]=re.findall(r'label %([.\w-]+)',l)
                assert len(self.br[b]) in (1,2)
                for t in self.br[b]:self.pred[t].add(b)
            if l.startswith('  ret void'):self.br[b]=[]
        assert not self.pred[first] and set(self.br)==set(self.blocks)
        assert all(self.pred[k]==t for k,t in decl.items())
        self.order=order={n:i for i,n in enumerate(self.blocks)}
        self.bit=bit={b:1<<i for b,i in order.items()}
        allmask=(1<<len(order))-1
        self.dom=dom={k:allmask for k in order};dom[first]=1
        diff=True
        while diff:
            diff=False
            for k in order:
                if k==first:continue
                x=allmask
                for p in self.pred[k]:x&=dom[p]
                new=x|bit[k]
                if new!=dom[k]:diff=True;dom[k]=new
        self.cyclic={}
        self.loops={}
        for k in order:
            for end in self.br[k]:
                if dom[k]&bit[end]:
                    todo=[k];region={end}
                    while todo:
                        t=todo.pop()
                        if t in region:continue
                        region.add(t);todo+=list(self.pred[t])
                    self.loops[k,end]=region
    def info(self,v):
        b=self.at[int(v['line'])]
        todo=self.br[b].copy();seen=set()
        while todo:
            u=todo.pop()
            if u not in seen:
                seen.add(u);todo+=self.br[u]
        loops=[f'{k}>{head}' for (k,head),nodes in self.loops.items() if b in nodes]
        doms=[w for w in self.blocks if self.dom[b]&self.bit[w]]
        assert not loops or b in seen
        last=doms[-6:]
        return b,int(b in seen),' '.join(loops),' '.join(f'{k}/{len(self.pred[k])}' for k in last)
def inspect():
    with (rawdir/'cfg.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash op name sites block in_cycle edges dominating_suffix'.split())
        for p in ('1c4b','ff6f','17af','5567','fd46'):
            q=key(p);_,text,b=reference(q)
            g=Graph(text)
            print(q['hash'],len(g.blocks),len(g.loops))
            for v in read(files/q['hash']/'individual.csv'):
                info=g.info(v)
                if int(v['sites'])>1:print(v['name'],v['sites'],*info)
                w.writerow([q['hash'],v['op'],v['name'],v['sites'],*info])
if __name__=='__main__':inspect()

