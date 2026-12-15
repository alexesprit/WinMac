"""Finite-domain unsigned range proof on typed compute AIR.

The caller must enforce the stated threadgroup dimensions on the PSO. A maximum
thread count alone does not constrain X, Y or Z. Only fold comparisons true on
the entire conservative domain. No reliance on a particular lane arrangement.
"""
import re,math,itertools
from functools import lru_cache
from tile import V,blocks
from demand import Graph

U32=2**32-1
class Unknown(Exception):pass
def need(x):
    if not x:raise Unknown

def metadata(s,threads):
    need(len(threads)==3 and all(type(x) is int and x>0 for x in threads) and math.prod(threads)<=1024)
    md=dict(re.findall(r'^!(\d+) = !\{(.*)\}$',s,re.M))
    entry=re.findall(r'^!air.kernel = !\{!(\d+)\}$',s,re.M)
    need(len(entry)==1 and s.count('define ')==1)
    record=md.get(entry[0],'')
    f=re.fullmatch(r'void \(.*\)\* @([-\w.$]+), !\d+, !(\d+), !(\d+)',record)
    need(f)
    count=md.get(f[3],'')
    need(count=='!"air.max_work_group_size", i32 '+str(math.prod(threads)))
    defn=re.search(r'^define void @'+re.escape(f[1])+r'\((.*)\) [^\n]*\{$',s,re.M)
    need(defn)
    args=defn[1].split(', ')
    found=[]
    tags=re.findall(r'!(\d+)',md.get(f[2],''))
    need(len(tags)==len(args))
    for index,tag in enumerate(tags):
        field=md.get(tag,'')
        need(field.startswith('i32 '+str(index)+', '))
        if field.startswith('i32 '+str(index)+', !"air.thread_position_in_threadgroup",'):
            m=re.fullmatch(r'<3 x i32> ('+V+r')',args[index])
            need(m)
            found.append(m[1])
    need(len(found)==1)
    sizes=re.findall(r'^@lds = .*?addrspace\(3\) global \[(\d+) x i32\]',s,re.M)
    need(len(sizes)==1)
    return found[0],int(sizes[0])

def induction(s):
    # The self-edge is the false branch. If its exit condition is an OR,
    # either disjunct provides an independent upper bound for its own phi.
    known={}
    for head,lines,_,(cond,exit,back) in blocks(s):
        if head!=back or head==exit:continue
        defs=dict(m.groups() for l in lines if (m:=re.fullmatch('  ('+V+') = (.*)',l)))
        both=re.fullmatch(r'or i1 ('+V+'), ('+V+')',defs.get(cond,''))
        for test in (both.groups() if both else (cond,)):
            a=re.fullmatch(r'icmp (eq|uge|ugt) i32 ('+V+r'), (\d+)',defs.get(test,''))
            if not a:continue
            op,step,limit=a[1],a[2],int(a[3])
            b=re.fullmatch(r'add i32 ('+V+r'), (\d+)',defs.get(step,''))
            if not b:continue
            phi,inc=b[1],int(b[2])
            c=re.fullmatch(r'phi i32 \[ (\d+), ('+V+r') \], \[ ('+V+r'), ('+V+r') \]',defs.get(phi,''))
            if not c or c[2]==head or c[3]!=step or c[4]!=head or inc<1:continue
            x=int(c[1]);group=set()
            for _ in range(64):
                group.add(x)
                x+=inc
                if x>U32:break
                if {'eq':x==limit,'uge':x>=limit,'ugt':x>limit}[op]:
                    known[phi]=frozenset(group)
                    break
    return known

def prove(s,threads):
    try:tid,words=metadata(s,threads)
    except Unknown:return s,[],{'metadata':1}
    graph=Graph(s)
    phis=induction(s)
    failed=set()
    @lru_cache(None)
    def domain(v,depth):
        need(depth<40 and v not in failed)
        if not v.startswith('%'):
            need(re.fullmatch(r'-?\d+',v))
            return frozenset([int(v)&U32])
        if v in phis:return phis[v]
        expr=graph.node.get(v,'')
        if m:=re.fullmatch(r'extractelement <3 x i32> '+re.escape(tid)+r', i(?:32|64) ([012])',expr):
            return frozenset(range(threads[int(m[1])]))
        m=re.fullmatch(r'(and|or|xor|shl|lshr|add|mul|sub)( exact| nuw| nsw)? i32 ([^, ]+), ([^, ]+)',expr)
        if not m:failed.add(v);raise Unknown
        left=domain(m[3],depth+1);right=domain(m[4],depth+1)
        need(len(left)*len(right)<=32768)
        answers=set()
        for a,b in itertools.product(left,right):
            if m[1] in ['shl','lshr']:need(b<32)
            if m[2]==' exact':need(m[1]=='lshr' and not a&((1<<b)-1))
            z={'and':lambda:a&b,'or':lambda:a|b,'xor':lambda:a^b,'shl':lambda:a<<b,
               'lshr':lambda:a>>b,'add':lambda:a+b,'mul':lambda:a*b,'sub':lambda:a-b}[m[1]]()
            if m[2]==' nuw':need(0<=z<=U32)
            if m[2]==' nsw':need(a<2**31 and b<2**31 and -2**31<=z<2**31)
            answers.add(z&U32)
            need(len(answers)<=4096)
        return frozenset(answers)

    changes=[];reject={}
    for k,expr in graph.node.items():
        m=re.fullmatch(r'icmp ult i32 ('+V+r'), (\d+)',expr)
        if not m or int(m[2]) not in [words,4*words]:continue
        try:values=domain(m[1],0)
        except Unknown:reject[k]='unknown';continue
        if max(values)>=int(m[2]):reject[k]='possible out of range';continue
        changes.append((k,m[1],len(values),min(values),max(values),int(m[2])))
        graph.lines[graph.loc[k]]=f'  {k} = icmp eq i32 0, 0'
    return ('\n'.join(graph.lines)+'\n' if changes else s),changes,reject
