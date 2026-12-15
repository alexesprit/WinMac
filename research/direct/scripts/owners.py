"""Experimental, offline sufficient condition for eliminating the remaining typed read fences.
Analyze the live graph before the view ablations. Requires a separate host binding check.
"""
from ssa import Backend,Unsupported,need,d,r
from collections import defaultdict,Counter
from itertools import product
import operator,math,csv,sys
from shapes import raw,work,sha
from pathlib import Path
from hashlib import sha256

# Every supported arithmetic node here operates on unsigned words or booleans.
BINS={'And':operator.and_,'Or':operator.or_,'Xor':operator.xor,'Shl':operator.lshift,
      'LShr':operator.rshift,'Add':operator.add,'Sub':operator.sub,'Mul':operator.mul}
CMP=dict(enumerate([operator.eq,operator.ne,operator.gt,operator.ge,operator.lt,operator.le],32))
MASK=(1<<32)-1

class Owners:
    def __init__(self,b):
        # Fail closed on unsupported effects or ABI. Operate on the same valid live graph
        # that was actually translated, never accept a caller-supplied list of output events.
        b.render()
        self.b=b
        self.effects=defaultdict(list)
        self.term={}
        self.views={}
        self.raw=set()
        self.flags=[]
        self.base=None
        for row in b.rows:
            if row[0]=='block':block=row[1]
            elif row[0] in ('cond','br','ret'):self.term[block]=row
            elif row[2:3]==['call']:
                op=row[3][6:]
                if op in ('bufferStore.f32','bufferLoad.f32'):
                    h,x=row[5:7]
                    kind=b.kind(h)
                    self.views[h]=kind
                    if kind==4106:self.effects[block].append((op,h,x))
                    else:need(kind==10 and op=='bufferLoad.f32','other writable view')
                if op=='rawBufferStore.i32':raise Unsupported('other writes')
                if op=='rawBufferLoad.f32':
                    h=row[5]
                    self.raw.add(h)
                    if b.defs[b.defs[h][4]][2]=='dx.op.createHandleFromBinding':
                        self.flags.append(row)
        self.coords={}
        for block,events in self.effects.items():
            need(len(events)%2==0,'unpaired')
            self.coords[block]=[]
            for rd,wr in zip(events[::2],events[1::2]):
                need(rd[0]=='bufferLoad.f32' and wr[0]=='bufferStore.f32' and rd[1:]==wr[1:],'unmatched read/write',rd,wr)
                self.coords[block].append(rd[1:])
        self.cut,self.region=self.suffix()
    def suffix(self):
        edges={k:(t[2:] if t[0]=='cond' else t[1:]) for k,t in self.term.items()}
        pred=defaultdict(set)
        for b,targets in edges.items():
            for t in targets:pred[t].add(b)
        dom={k:set(edges) for k in edges}
        dom['b0']={'b0'}
        need(self.coords and not pred['b0'],'missing output')
        changed=True
        while changed:
            changed=False
            for k in edges:
                if k=='b0':continue
                need(pred[k],'dead block')
                base={k}|set.intersection(*(dom[p] for p in pred[k]))
                if base!=dom[k]:dom[k]=base;changed=True
        dominators=set.intersection(*(dom[k] for k in self.coords))
        start=max(dominators,key=lambda k:len(dom[k]))
        visiting=set();seen=set()
        def visit(block):
            need(block not in visiting,'recurring output')
            if block in seen:return
            visiting.add(block)
            for dst in edges[block]:visit(dst)
            visiting.remove(block);seen.add(block)
        visit(start)
        need(set(self.coords)<=seen,'uncovered output')
        return start,seen
    def get(self,k):
        if k in self.cache:return self.cache[k]
        need(k not in self.path,'cyclic address')
        self.path.add(k)
        ty,op,*a=self.b.defs[k]
        get=self.get
        if op=='int':v=int(a[0])&((1<<int(ty[1:]))-1)
        elif op=='bin':
            fn,left,right=a
            need(fn in BINS and ty in ('i32','i1'),'unknown arithmetic')
            x,y=get(left),get(right)
            if fn in ('Shl','LShr'):need(y<int(ty[1:]),'invalid shift')
            v=BINS[fn](x,y)&((1<<int(ty[1:]))-1)
        elif op=='cmp':
            mode,left,right=a
            need(int(mode) in CMP,'comparison',mode)
            v=int(CMP[int(mode)](get(left),get(right)))
        elif op=='select':
            c,x,y=a
            v=get(x if get(c) else y)
        elif op=='phi':
            # Overapproximate entry and any internal joins. Never resolve a lane
            # from the previous block chosen by the Python interpreter alone.
            vs={get(arg) for arg in a[::2]}
            need(len(vs)==1,'divergent live-in',k)
            v=vs.pop()
        elif op=='cast' and ty=='i32' and a[0]=='Bitcast' and self.b.defs[a[1]][0]=='float':
            v=get(a[1])
        elif op=='extract':
            src,channel=a
            field=int(channel)
            typ,how,fn,_,*args=self.b.defs[src]
            need(how=='call','unsupported extract')
            if fn=='dx.op.cbufferLoadLegacy.i32':
                need(self.b.kind(args[0])==13,'not b0')
                # The two supported hosts bind eight constant words and a separate t255.
                v=self.const[self.b.num(args[1])*4+field]
            elif fn=='dx.op.rawBufferLoad.f32':
                handle,idx,extra,mask,align=args
                need(self.handles[handle]=='params','non-uniform resource input')
                off=get(idx)
                need(off%4==0 and (self.b.num(mask)>>field)&1 and off//4+field<8,'constant OOB')
                v=self.params[off//4+field]
            else:raise Unsupported('data-dependent',fn)
        elif op=='call' and a[0] in ('dx.op.threadIdInGroup.i32','dx.op.groupId.i32'):
            need(self.xyz is not None,'nonuniform handle')
            v=self.xyz[a[0]=='dx.op.groupId.i32'][self.b.num(a[2])]
        else:raise Unsupported('unknown value',ty,op,k)
        self.path.remove(k)
        self.cache[k]=v
        return v
    def bindings(self,slot,roles):
        self.handles={}
        self.xyz=None
        self.cache={}
        self.path=set()
        self.const=[0]*4+[slot*32]+[0]*3
        need(0<=slot<=2097151-3 and sorted(roles)==['output','params','read','read'],'roles')
        # b0 and t255 are distinct. All the other handles must use root-based
        # uniform heap indices and the four views checked by the host.
        for h in [*self.raw,*self.views]:
            creator=self.b.defs[self.b.defs[h][4]]
            if creator[2]=='dx.op.createHandleFromBinding':
                need(h in self.raw and self.b.record(creator[4],'ResBind')==(255,255,1,0),'root resource')
                self.handles[h]='flags'
            else:
                need(creator[2]=='dx.op.createHandleFromHeap','unknown origin')
                i=self.get(creator[4])-slot
                need(0<=i<len(roles),'slot')
                role=roles[i]
                expected='params' if h in self.raw else 'read' if self.views[h]==10 else 'output'
                need(role==expected,'alias or wrong binding',i,role,expected)
                self.handles[h]=role
        for row in self.flags:
            off=self.get(row[6])
            need(off%4==0 and 0<=off//4-slot<3 and self.b.num(row[8])==1,'flags range')
    def check(self,params,groups,slot,roles,width):
        self.params=params
        need(len(params)==8 and all(0<=v<=MASK for v in params),'parameter ABI')
        need(len(groups)==3 and min(groups)>0 and math.prod(groups)*math.prod(self.b.threads)<=65536,'budget')
        self.bindings(slot,roles)
        common=self.cache.copy()
        used={}
        def space(dims):return product(*(range(n) for n in dims))
        for group in space(groups):
            for lane in space(self.b.threads):
                self.xyz=(lane,group)
                self.cache=common.copy()
                block=self.cut
                while True:
                    for h,coord in self.coords.get(block,()):
                        idx=self.get(coord)
                        need(self.handles[h]=='output' and 0<=idx<width,'range',idx)
                        if idx in used:raise Unsupported('collision',idx,used[idx],self.xyz)
                        used[idx]=self.xyz
                    term=self.term[block]
                    if term[0]=='ret':break
                    if term[0]=='br':block=term[1]
                    else:block=term[2] if self.get(term[1]) else term[3]
        return used
def program(h):return (d/f'h{h}-both.ssa').read_text()
def graph(h):return Owners(Backend(program(h),'inline'))
def case(h,m,k,n,s,slot=39):
    t=8 if h else 16
    g=(m+4*t-1)//(4*t),(n+4*t-1)//(4*t),1
    roles=('read','read','output','params') if h==1 else ('read','output','read','params')
    return (4000,8,12,0,m,k,n,s),g,slot,roles,262144 if h==1 else 65536

def sweep(dest=None):
    graphs=list(map(graph,range(3)))
    rows=list(csv.DictReader((raw/'counts.csv').open()))
    with (dest or r/'module-owners.csv').open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('h m k n slice slot groups_x groups_y threads_x cut suffix pairs owners start end sha'.split())
        for row in rows:
            h,m,k,n,s=list(map(int,row.values()))[:5]
            p=graphs[h]
            args=case(h,m,k,n,s)
            owners=p.check(*args)
            channels=1 if h==1 else 4
            first=32000//channels
            # Independent coverage check for these dimensions. The proof does not
            # need complete coverage, only that every dynamic pair is exclusive.
            need(set(owners)==set(range(first,first+m*n//channels)),'coverage',h,m,k,n,s)
            w.writerow([h,m,k,n,s,args[2],*args[1][:2],p.b.threads[0],p.cut,len(p.region),sum(map(len,p.coords.values())),
                        len(owners),min(owners),max(owners),sha256(program(h).encode()).hexdigest()])
    print(len(rows),'dispatch cases, complete exclusive coverage')
if __name__=='__main__':sweep()
