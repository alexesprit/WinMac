"""Check concrete operand routing on live FP16 graphs. No production rewrites.

Compile a private straight-line CPU probe retaining control, loads, stores,
phases and logical resource indices. Each half carries an address token.
The arithmetic matcher supplies ordered inputs. No numerical conclusions.
"""
from matrix_mutations import *
class Route:
    def __init__(self,text,i):
        g=self.g=Pattern(text)
        require(g.identify()=='tiled','not a tile')
        self.idx=i;self.store=g.defs
        self.slots={}
        index=0
        for name,args in self.store.items():
            if name[0]!='v':continue
            self.slots[name]=index
            index+=4 if args[0]in ('dx.types.CBufRet.i32','dx.types.ResRet.f32')else 1
        self.count=index
        self.barriers=g.nodes('void','call','dx.op.barrier')
        self.loop=singleton({g.block[k]for k in g.chains})
        self.trace=[]
        self.last={};self.finals={}
        for j,(last,(first,p,b,x,y)) in enumerate(sorted(g.chains.items())):
            self.last[last]=j
            v=g.final[last]
            self.finals[v]=j
            for q in (x,y):
                for a,b in zip(*q):
                    self.trace.append(f'note(&s->dst[{j}],{self.token(*a)},{self.token(*b)});')
        self.check_control()
    def check_control(self):
        # Require that typed values or LDS data cannot affect the path or
        # address. Deliberately taint both arms of every select and all PHIs.
        g=self.g
        dep=defaultdict(set);source=set();control=set()
        for k,v in g.defs.items():
            ty,op,*a=v
            if op=='load' or (op=='call' and a[0]=='dx.op.bufferLoad.f32'):source.add(k)
            for x in a:
                if x in g.defs:dep[x].add(k)
            if op=='call'and a[0]in ('dx.op.bufferLoad.f32','dx.op.bufferStore.f32','dx.op.rawBufferLoad.f32'):
                control.update(a[2:5])
            if op in ('gep','load'):control.add(a[-1])
            if op=='store':control.add(a[0])
        control.update(v[1] for v in g.terms.values()if v[0]=='cond')
        taint=set(source)
        while source:
            k=source.pop()
            for use in dep[k]:
                if use not in taint:source.add(use);taint.add(use)
        self.ambiguous=taint&control
        self.checked=len(control)
        # Check path sensitivity at run time for the ambiguous subgraph.
        self.mark=set(self.ambiguous)
        todo=list(self.mark)
        while todo:
            k=todo.pop()
            for dep0 in g.defs[k][2:]:
                if dep0 in taint and dep0 not in self.mark:
                    self.mark.add(dep0);todo.append(dep0)
    def fetch(self,k,c=0):
        if k in self.slots:return 'V('+str(self.slots[k]+c)+')'
        if self.store[k][1]=='undef':return '0u'
        n=self.g.const(k)
        require(n is not None and n<=0xffffffff,'literal '+k)
        return str(n)+'u'
    def token(self,k,pos):
        return f'(({self.fetch(k)}>>{8*pos})&65535u)'
    def expression(self,k,ty,op,*a):
        get=self.fetch;g=self.g
        if op=='cast':
            tag,x=a
            if tag=='FpTrunc':return [get(x)+'&65535u']
            require(tag in ('Bitcast','ZExt'),'cast')
            return [get(x)]
        if op=='extract':return [get(a[0],int(a[1]))]
        if op=='bin' and ty=='float':
            # The local graph matcher verifies rounding and the two feedback
            # edges. Use chain labels for the loop result and check the output.
            if k in self.last:return [str(self.last[k]+1)+'u']
            if k in self.finals:
                n=self.finals[k]
                c,p=a[1:]
                if self.g.operation(self.g.source(c)[0])=='phi':p,c=c,p
                return [f'tail(&s->dst[{n}],{get(c)},{get(p)},{n})']
            return ['0u']
        if op in ('bin','cmp'):
            fn,x,y=a
            symbols={'Add':'+','Sub':'-','Mul':'*','Or':'|','And':'&','Xor':'^',
                '32':'==','33':'!=','34':'>','35':'>=','36':'<','37':'<='}
            if fn in symbols:return [get(x)+symbols[fn]+get(y)]
            shift={'Shl':'shl','LShr':'shr','AShr':'sar'}[fn]
            return [f'{shift}({get(x)},{get(y)})']
        if op=='select':return [get(a[0])+'?'+get(a[1])+':'+get(a[2])]
        if op=='gep':
            require(a[1]=='g0' and g.const(a[2])==0,'LDS base')
            return [get(a[3])]
        if op=='load':return ['lread('+get(a[0])+')']
        if op=='store':return ['lwrite('+get(a[0])+','+get(a[1])+')']
        if op=='call':
            full,code,*args=a
            fn=full.removeprefix('dx.op.')
            if fn=='threadIdInGroup.i32':return [['px','py'][g.const(args[0])]]
            if fn=='groupId.i32':return [['gx','gy'][g.const(args[0])]]
            if fn=='createHandleFromBinding':
                role=tuple(g.const(x)for x in g.defs[args[0]][2:])
                return [{(0,0,0,2):'4u',(255,255,1,0):'5u'}[role]]
            if fn=='createHandleFromHeap':return [get(args[0])+'-slot']
            if fn=='annotateHandle':return [get(args[0])]
            if fn=='cbufferLoadLegacy.i32':
                require(g.const(args[1])==1,'root')
                return ['slot*32','0u','0u','0u']
            if fn=='rawBufferLoad.f32':
                name,idx,_,mask,align=args
                return [f'field({get(name)},{get(idx)},{ch},{get(mask)})'if (g.const(mask)>>ch)&1 else '0u'for ch in range(4)]
            if fn=='bufferLoad.f32':
                name,idx,_=args
                return [f'load_tag({get(name)},{get(idx)},{ch})'for ch in range(4)]
            if fn=='bufferStore.f32':
                name,idx,_,*fields,mask=args
                return [f'write_tag({get(name)},{get(idx)},{ch},{get(x)})'for ch,x in enumerate(fields)if g.const(mask)>>ch&1]
            if fn in ('legacyF16ToF32','legacyF32ToF16'):return [get(args[0])+'&65535u']
            if fn=='tertiary.f32':return ['0u']
        raise Reject((k,ty,op,a))

    def tainted(self,k):
        return 'T('+str(self.slots[k])+')' if k in self.mark else '0'
    def tag(self,op,a):
        t=self.tainted
        if op=='load' or (op=='call' and a[0]=='dx.op.bufferLoad.f32'):return '1'
        if op=='select':
            return f'{t(a[0])}|({self.fetch(a[0])}?{t(a[1])}:{t(a[2])})'
        return '|'.join(t(v)for v in a if v in self.mark)or '0'
    def guard(self,a):
        return [f'test(!{self.tainted(v)},"data-dependent {v}");'for v in a if v in self.ambiguous]
    def enter(self,k,read):
        phi=self.store[k][2:]
        require(len(phi)%2==0,'phi')
        return ''.join(f's->from=={edge[1:]}?{read(v)}:'for v,edge in zip(phi[::2],phi[1::2]))+'(fail("wrong edge"),0u)'
    def emit(self):
        tx,ty,tz,words,inline=self.g.header
        require(tx==ty and tz==1 and inline==32,'dispatch')
        tags={'TX':tx,'TY':ty,'WORDS':words,'VALUES':self.count}
        tags.update(zip(['ASLOT','BSLOT','CSLOT','WIDTH'],[0,1,2,1] if self.idx==1 else [2,0,1,4]))
        out=[f'#define {k} {v}u'for k,v in tags.items()]
        out+=['#include "matrix_route.h"','#define V(k) s->value[k]','#define T(k) s->tainted[k]',
              'static U advance(Lane *s,U px,U py){','switch(s->pc){case 0: goto b0;']
        for k in self.barriers:out.append(f'case {k[1:]}: goto after{k};')
        out+=['default:fail("resume");return 0;', '}']
        for b,term in self.g.terms.items():
            out.append(b+': test(++s->steps<20000,"loop");')
            head=[];body=[]
            for k in self.g.rows[b]:
                ty,op,*a=self.store[k]
                if op=='phi':
                    head.append('U z'+k+'='+self.enter(k,self.fetch)+';')
                    body.append(self.fetch(k)+'=z'+k+';')
                    if k in self.mark:
                        head.append('U t'+k+'='+self.enter(k,self.tainted)+';')
                        body.append(self.tainted(k)+'=t'+k+';')
                    continue
                if k in self.barriers:
                    require(self.g.const(a[1])==80,'not a barrier')
                    body+=[f'test(({self.fetch(a[2])}&9u)==9u,"missing sync");',
                          f's->pc={k[1:]};return s->pc;',f'after{k}:;']
                    continue
                if op in ('gep','load','store')or (op=='call'and a[0].startswith(('dx.op.buffer','dx.op.rawBuffer'))):
                    body.append('reason_tag='+k[1:]+';')
                    terms=a[2:5]if op=='call'else a[:1]if op=='store'else a
                    body+=self.guard(terms)
                if k in self.mark:body.append(self.tainted(k)+'='+self.tag(op,a)+';')
                for j,expr in enumerate(self.expression(k,ty,op,*a)):
                    body.append(('' if ty=='void'else self.fetch(k,j)+'=')+expr+';')
            if head:out+=['{',*head,*body[:len(head)],'}']
            out+=body[len(head):]
            if b==self.loop:out+=self.trace
            out.append('s->from='+b[1:]+';')
            if term[0]=='cond':
                _,x,y,z=term
                out+=self.guard([x])
                out.append(f'if({self.fetch(x)})goto {y};else goto {z};')
            elif term[0]=='br':out.append('goto '+term[1]+';')
            elif term[0]=='ret':out.append('return 0;')
            else:raise Reject(term)
        return '\n'.join(out+['}',''])
def plan(task,i,all_sizes):
    freq,_=workload(task)
    q=[(50,128,128),(21,32,3),(21,32,32)][i]
    dims=sorted((m,k,n)for h,m,k,n,s in freq if h==i)if all_sizes else [q]
    return [[*p,0,fl,slot]for p in dims for fl,slot in [(0,39),(1,0),(1,137)]]
def route(task,label,i,stage):
    dest=raw/label;out=data/label
    if task=='run':
        for a in (dest,out):a.mkdir(exist_ok=True)
    f=study/f'h{i}-fp16.ssa'
    g=Route(f.read_text(),i)
    source=g.emit()
    target=out/f'trace{i}.c';exe=out/f'trace{i}'
    assign(task,target,source)
    cmd=['xcrun','clang','-std=c11','-O1','-I',str(src),str(target),'-o',str(exe)]
    if task=='run' and not exe.exists():
        with (dest/f'build{i}.log').open('x')as log:sp.run(cmd,stdout=log,stderr=log,check=True)
    assign(task,dest/f'id{i}.json',json.dumps(dict(src=sha(target),header=sha(src/'matrix_route.h'),exe=sha(exe),
        ssa=sha(f),control=g.checked,ambiguous=sorted(g.ambiguous),commands=cmd),indent=2))
    inputs=plan(task,i,stage=='all')
    original=''.join(' '.join(map(str,line))+'\n' for line in inputs)
    run=sp.run([exe],input=original.encode(),capture_output=True,timeout=45)
    assign(task,dest/f'{stage}{i}.in',original)
    assign(task,dest/f'{stage}{i}.csv',run.stdout)
    assign(task,dest/f'{stage}{i}.log',run.stderr)
    print(label,i,stage,run.returncode,run.stderr.decode()[:170],flush=True)
    run.check_returncode()
    result=rows(dest/f'{stage}{i}.csv')
    assert len(result)==len(inputs)
    for p,line in zip(inputs,result):
        m,k,n,s,fl,slot=p
        assert [int(line[k])for k in ('m','k','n','flags','slot','checked_mac','words')]==[m,k,n,fl,slot,m*k*n,m*n]
    print(len(inputs),sum(int(row['checked_mac'])for row in result),'MAC pairs',len(g.ambiguous),'guarded values')
if __name__=='__main__':
    task,label,stage,*idx=sys.argv[1:];locations(task)
    assert stage in ('pilot','all')
    for i in (map(int,idx)if idx else range(3)):route(task,label,i,stage)
