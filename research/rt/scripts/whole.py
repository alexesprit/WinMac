"""Inspect resource bindings of the high-cost Gather program. Local graphs only."""
from pathlib import Path
import csv,sys,re,collections,struct
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from rt_graph import rows,file,sha,root,a as direct,sp
a=root/'rt/artifacts/whole'
r=root/'rt/raw/whole'
for p in (a,r):p.mkdir(exist_ok=True)
g='776d835da5ffa646'
other='8bbcbda6008eaa37'
base=[0,0,0,0,32*16,32*272,32*528,32*784]
class Program:
    def __init__(self,h=g):
        self.h=h
        self.graph=direct/(h+'.ssa')
        self.code=self.graph.read_text()
        self.d={};self.at={};self.br={}
        b='head'
        for l in self.code.splitlines():
            name,*args=l.split()
            if name=='block':b=args[0]
            if name in ['br','cond','ret']:self.br[b]=[name,*args]
            if re.fullmatch('[cvg][0-9]+',name):
                self.d[name]=args
                self.at[name]=b
    def lit(self,key):
        ty,op,*args=self.d[key]
        if op in ('float','int'):return int(args[0])
        if op=='record':return tuple(map(self.lit,args))
        if op=='undef':return None
        raise ValueError(key)
    def addr(self,key):
        if key[0]=='c':return self.lit(key)
        ty,op,*args=self.d[key]
        x=args[0]
        mask=0xffffffff
        if ty=='i32' and op=='extract':
            _,f,n,_,h,idx=self.d[x][:6]
            if n=='dx.op.cbufferLoadLegacy.i32' and self.d[h][2]=='dx.op.annotateHandle':
                return base[self.lit(idx)*4+int(args[1])]
        if op=='bin' and x in ['Add','LShr','Shl','And','Mul']:
            l,w=self.addr(args[1]),self.addr(args[2])
            if x=='Add':return (l+w)&mask
            if x=='Mul':return l*w&mask
            if x=='LShr':return l>>w
            if x=='Shl':return l<<w&mask
            return l&w
        if op=='cmp' and x=='34':return self.addr(args[1])>self.addr(args[2])
        if op=='select':return self.addr(args[1] if self.addr(x) else args[2])
        raise ValueError(key)
    def handles(self):
        values={}
        for k,q in self.d.items():
            if q[2:3]!=['dx.op.annotateHandle']:continue
            kind,prop=self.lit(q[-1])
            obj=q[-2]
            ty,op,fn,code,*args=self.d[obj]
            if fn=='dx.op.createHandleFromHeap':
                assert list(map(self.lit,args[1:]))==[0,0]
                index=self.addr(args[0]);origin='heap'
            else:
                assert fn=='dx.op.createHandleFromBinding'
                index=self.lit(args[1]);origin='fixed'
            values[k]=origin,index,kind,prop
        return values
    def describe(self):
        bindings=self.handles()
        ops=collections.defaultdict(list)
        for k,q in self.d.items():
            if q[1]!='call' or q[2]=='dx.op.annotateHandle':continue
            for x in q[4:]:
                if x in bindings:ops[x].append((k,q[2][6:].split('.')[0]))
        with (r/(self.h+'-handles.csv')).open('w') as fp:
            w=csv.writer(fp);w.writerow('id block origin index kind prop uses ops'.split())
            for k,v in bindings.items():
                w.writerow([k,self.at[k],*v,len(ops[k]),' '.join(sorted({n for j,n in ops[k]}))])
        usage=collections.defaultdict(set)
        for k,(ori,idx,kind,prop) in bindings.items():
            if ori=='heap':usage[idx].add((kind,prop))
        print(self.h,'heap',len(usage),collections.Counter(t for values in usage.values() for t in values),'multi',[x for x,y in usage.items() if len(y)>1])
        print('static',sorted({v for v in bindings.values() if v[0]=='fixed'}))
if __name__=='__main__':
    for h in (g,other):Program(h).describe()
