"""Conditional AIR peephole. Requires an immutable non-aliasing descriptor and
record buffer throughout execution. Keep the bypass edge and hard backedge guard.
Run only on the private fixture and explicitly isolated compilation controls."""
from coeff_scan import *
from traversal import Graph,var
class Refusal(Exception):pass
def need(test,why):
    if not test:raise Refusal(why)
def match(expr,rhs,why):
    m=re.fullmatch(expr,rhs)
    need(m is not None,why)
    return m.groups()
def edit(rhs,repl):
    return names.sub(lambda m:repl.get(m[0],m[0]),rhs)
tok='('+var+')'
class Plan:
    def __init__(self,g,site,accept_equality=False):
        self.g=g
        b,index,start,loads,body=site
        self.b=b;self.index=index;self.body=body
        self.prefix='%rows.'+b[1:]+'.'
        need(start==1 or (accept_equality and start==2),'different first row')
        self.equality=start==2
        need(g.pred[b]>={b} and len(g.pred[b])==2,'not one natural entry')
        self.pre,=g.pred[b]-{b}
        lines=g.lines[b];self.ops=lines[3:-1]
        self.phis=lines[:3]
        self.initial={};self.carried={}
        for k in self.phis:
            ty,x,src,y,other=match(r'phi (i32|float) \[ '+tok+', '+tok+r' \], \[ (\S+), '+tok+r' \]',g.s[k],'phi form')
            need((src,other)==(b,self.pre),'phi direction')
            self.initial[k]=y;self.carried[k]=x
        self.trip,iv,self.acc=self.phis
        need((iv,self.initial[self.trip],self.initial[index])==(index,'0','1'),'induction seeds')
        self.ty=g.s[self.acc].split()[1]
        for k in (self.trip,index):
            need(g.s[self.carried[k]]=='add i32 '+k+', 1','not unit stride')
        term=g.s[lines[-1]]
        self.cond,self.end,back=match('br i1 '+tok+', label '+tok+', label '+tok,term,'exit form')
        need(back==b,'backedge')
        self.enter=g.s[g.lines[self.pre][-1]]
        _,a,z=match('br i1 '+tok+', label '+tok+', label '+tok,self.enter,'entry form')
        need({a,z}=={self.end,b},'entry targets')
        first,guard=match('or i1 '+tok+', '+tok,g.s[self.cond],'exit disjunction')
        need(g.s[guard]=='icmp ugt i32 '+self.carried[self.trip]+', 16383','trip cap')
        op='eq' if self.equality else 'uge'
        limit,=match('icmp '+op+' i32 '+re.escape(self.carried[index])+', '+tok,g.s[first],'exit bound')
        self.count,=match('lshr i32 '+tok+', 24',g.s[limit],'count byte')
        self.result=self.carried[self.acc]
        liveout={(k,z) for k in lines for z in g.users[k] if g.block[z]!=b}
        need(len(liveout)==1,'multiple live-outs')
        value,out=next(iter(liveout));self.out=out
        self.edge=f'[ {self.result}, {b} ]'
        need(value==self.result and g.block[out]==self.end and self.edge in g.s[out],'exit edge')
        need([v for v in g.lines[self.end] if g.s[v].startswith('phi ')]==[out],'additional exit phi')
        tests={};choices={};memory=[]
        for k in self.ops:
            rhs=g.s[k];op=rhs.split()[0]
            need(k.startswith('%') and op in 'add bitcast fneg fmul fadd and or lshr zext icmp select call getelementptr load'.split(),'non-speculatable op')
            if op=='call':
                name,=match(r'call reassoc nsz arcp contract afn float @air\.(fma\.f32|fast_saturate\.f32)\(.*\)',rhs,'unexpected call')
                need(name in g.pure,'missing readnone attribute')
            if op=='load':
                match(r'load i32, i32 addrspace\(1\)\* '+tok+', align 4',rhs,'unrecognized memory')
                memory.append(k)
            if m:=re.fullmatch(r'icmp eq i32 '+re.escape(index)+r', ([1-7])',rhs):tests[k]=int(m[1])
            if m:=re.fullmatch('select i1 '+tok+', i32 '+tok+', i32 '+tok,rhs):
                if m[1] in tests:choices[k]=m.groups()
        need(sorted(tests.values())==list(range(start,8)) and len(choices)==4*(8-start),'row coverage')
        need(all(g.users[k]<=choices.keys() and len(g.users[k])==4 for k in tests),'condition also used elsewhere')
        self.tests=tests;self.choices=choices
        need(loads==len(memory)<=1 and (not memory or memory==[self.count]),'other memory')
        self.addr=set()
        if self.count in self.ops:
            need(memory==[self.count],'not direct count load')
            pending=[self.count]
            while pending:
                v=pending.pop()
                if v in self.addr or g.block.get(v)!=b:continue
                need(v==self.count or g.s[v].split()[0] in ['lshr','zext','bitcast','getelementptr','add','or','and'],'variant address')
                self.addr.add(v);pending.extend(names.findall(g.s[v]))
        else:need(not memory and g.block.get(self.count)!=b,'noninvariant count')
    def apply(self,text,policy):
        g=self.g;b=self.b;tag=self.prefix
        need(tag not in text,'collision')
        key='\n'+self.body
        need(text.count(key)==1,'changed header')
        pre,post=text.split(key)
        # Branch targets are unique to this entry and the original backedge.
        entry='\n  '+self.enter+'\n'
        need(pre.count(entry)==1,'changed entry')
        pre=pre.replace(entry,'\n  '+self.enter[:len(self.enter)-len(b)]+tag+'1\n')
        oldout='\n  '+self.out+' = '+g.s[self.out]+'\n'
        need(post.count(oldout)==1,'changed exit')
        labels=[];nextin=dict(self.initial);code=''
        if policy=='hoist':
            need(self.addr,'count already hoisted')
            code+='\n'+tag[1:]+'1:\n'
            ids={v:tag+'ptr.'+v[1:] for v in self.addr}
            for v in self.ops:
                if v in self.addr:code+=f'  {ids[v]} = '+edit(g.s[v],ids)+'\n'
            code+='  br label '+b+'\n'
            tail=self.body.replace(', '+self.pre+' ]',', '+tag+'1 ]')
            tail=tail.replace(self.count+' = '+g.s[self.count],self.count+' = or i32 '+ids[self.count]+', 0')
            return pre+code+'\n'+tail+post
        exits={'peel':set(range(1,8)),'pred':{7},'middle':{3,7},'one':{1,7}}[policy]
        for n in range(1,8):
            base=tag+str(n)
            code+='\n'+base[1:]+':\n'
            alias={**nextin,**{v:base+'.'+v[1:] for v in self.ops}}
            for v in self.ops:
                if v in self.tests:continue
                if v in self.choices:
                    cond,x,y=self.choices[v]
                    src=x if self.tests[cond]==n else y
                    alias[v]=alias.get(src,src)
                else:code+=f'  {alias[v]} = '+edit(g.s[v],alias)+'\n'
            if n>1 and n-1 not in exits:
                state=base+'.keep'
                code+=f'  {state} = select i1 {done}, {self.ty} {nextin[self.acc]}, {self.ty} {alias[self.result]}\n'
                alias[self.result]=state
            nextin={k:alias[v] for k,v in self.carried.items()}
            # Equality is true for only a single iteration. A skipped
            # exit must keep the result and terminate the current window.
            if self.equality and n>1 and n-1 not in exits:
                code+=f'  {base}.done = or i1 {done}, {alias[self.cond]}\n'
                done=base+'.done'
            else:done=alias[self.cond]
            target=tag+str(n+1) if n<7 else b
            if n in exits:
                code+=f'  br i1 {done}, label {self.end}, label {target}\n'
                labels.append(f'[ {alias[self.result]}, {base} ]')
            else:code+='  br label '+target+'\n'
        tail=self.body
        for k,init in self.initial.items():
            old=f'[ {init}, {self.pre} ]';new=f'[ {nextin[k]}, {base} ]'
            need(tail.count(old)==1,'changed seed')
            tail=tail.replace(old,new)
        # Keep unnamed IDs in order. Exposing false predicates lets the target
        # fold all four chains. Index >= 8 through the guarded tail.
        for v in self.tests:
            old='select i1 '+v+','
            need(tail.count(old)==4,'unexpected test use')
            tail=tail.replace(old,'select i1 false,')
        out=oldout.replace(self.edge,', '.join(labels+[self.edge]))
        return pre+code+'\n'+tail+post.replace(oldout,out)
def graph(text):
    g=Graph(text,True)
    g.pure=set()
    for name,attr in re.findall(r'\ndeclare float @air\.([\w.]+)\(.*?\) (?:local_unnamed_addr )?(#\d+)\n',text.replace('\n','\n\n')):
        if '\nattributes '+attr+' = { nounwind readnone }' in text:g.pure.add(name)
    return g
