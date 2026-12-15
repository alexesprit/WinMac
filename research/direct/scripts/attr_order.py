"""Test AIR block order alone, including inverse order under equivalent CFGs."""
from attr_native import *
def name(s):
    # Numeric local references collide with LLVM's implicit numbering after a
    # permutation. Name those values, including the unlabeled entry block.
    pos=s.index('define void @main(')
    end=s.index('\n}',pos)
    body=s[pos:end]
    assert 'studyN' not in body and not re.search(r'%\d+\b = type',s)
    sig=body.splitlines()[0]
    if body.splitlines()[1].startswith(' '):
        indices=list(map(int,re.findall(r'%(\d+)\b',sig)))
        assert indices==list(range(len(indices)))
        body=body.replace(sig+'\n',sig+f'\nstudyN{len(indices)}:\n',1)
    body=re.sub(r'^(\d+):',r'studyN\1:',body,flags=re.M)
    body=re.sub(r'%(\d+)\b',r'%studyN\1',body)
    return s[:pos]+body+s[end:]
class CFG:
    def __init__(self,s):
        s=name(s)
        pos=s.index('\n',s.index('define void @main('))+1;end=s.index('\n}',pos)
        self.prefix=s[:pos];self.post=s[end:]
        self.blocks={}
        marks=list(re.finditer(r'^([-\w.$]+):',s[pos:end],re.M))
        assert marks[0].start()==0
        self.out={}
        for i,m in enumerate(marks):
            label=m[1]
            stop=marks[i+1].start() if i+1<len(marks) else end-pos
            body=s[pos+m.start():pos+stop].rstrip()
            self.blocks[label]=body
            edge=re.findall(r'label %([-\w.$]+)',body)
            assert (edge and re.search(r'^  (br |switch )',body,re.M)) or body.endswith(('ret void','unreachable'))
            self.out[label]=edge
        assert len(marks)==len(self.blocks)
        self.order=list(self.blocks)
        # Reverse postorder using the IR successor order, as in FunctionWriter.cpp.
        self.postorder=[]
        seen=set()
        stack=[(self.order[0],False)]
        while stack:
            x,post=stack.pop()
            if post:self.postorder.append(x)
            elif x not in seen:
                seen.add(x)
                stack.append((x,True))
                stack.extend((y,False) for y in reversed(self.out[x]))
        self.rpo=self.postorder[::-1]+[x for x in self.order if x not in seen]
        assert len(seen)==len(self.order)==len(self.rpo)
    def render(self,order):
        assert len(order)==len(set(order))==len(self.blocks)
        assert order[0]==self.order[0]
        # Preserve each instruction and successor list, including every phi input.
        return self.prefix+'\n\n'.join(self.blocks[x] for x in order)+self.post
    def layout(self,order):
        ids={x:i for i,x in enumerate(order)}
        return [[ids[y] for y in self.out[x]] for x in order]
def llvm14(s,operation):
    with llvm.create_context() as ctx,llvm.parse_assembly(s,context=ctx) as mod,llvm.create_module_pass_manager() as pm:
        if operation=='lower':pm.add_lower_switch_pass()
        elif operation=='lsr':pm.add_loop_strength_reduce_pass()
        else:raise ValueError(operation)
        pm.run(mod);mod.verify()
        return str(mod)
def panel(task):
    data=[];layouts=[]
    for key,geom,l,r in jobs():
        left=read(l)
        flags=attrs(left);plain=attrs(read(r))
        named=CFG(left)
        def add(tag,p,s,table):
            data.append(generate(task,key,tag,p,s,table))
        if '%studyN' in named.prefix:
            add('named',l,named.render(named.order),flags)
        switched=bool(left.count('\n  switch '))
        left_order=named.render(named.rpo)
        if named.order!=named.rpo:
            add('rpo',l,left_order,flags)
            if flags!=plain and not switched:
                add('rpo-plain',l,change(left_order,plain),plain)
        if switched:
            old=llvm14(left,'lower')
            assert '\n  switch ' not in old
            add('lower',l,old,flags)
            named=CFG(old)
            add('lower-rpo',l,named.render(named.rpo),flags)
            add('lower-rpo-plain',l,change(named.render(named.rpo),plain),plain)
        neither=path(key,'neither')
        alt=CFG(read(neither))
        same=named.layout(named.rpo)==alt.layout(alt.order)
        layouts.append([key,int(switched),len(named.order),len(alt.order),
                        sum(a!=b for a,b in zip(named.order,named.rpo)),int(alt.order==alt.rpo),int(same)])
        if same and named.order!=named.rpo:
            inverse=dict(zip(named.rpo,alt.order))
            dest=[inverse[x] for x in named.order]
            assert named.layout(named.order)==alt.layout(dest)
            back=alt.render(dest)
            add('inverse',neither,back,plain)
            if key not in ('mat','hair'):
                add('inverse-decl',neither,change(back,flags),flags)
        print(key,*layouts[-1][1:],len(data),flush=True)
    u.save(logs/'block-layout.csv','key lowered blocks fork_blocks moved fork_rpo same_cfg',layouts,task)
    u.save(logs/'block.csv','key variant source lib bc attrs fmf nowrap_exact calls',data,task)
if __name__=='__main__':panel(sys.argv[1])
