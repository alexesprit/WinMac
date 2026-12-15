"""Optional specialization of proven view-format tests in one Metal library.
The AIR test remains the fallback whenever key 42 is undefined.
"""
from fc_control import *
import view_proof as vp
sys.path.insert(0,str(root/'msc/scripts'))
import mix_compile as mx
import mix_device as md
def module_header(t):
    assert not any(s in t for s in ['air.function_constants','@air.is_function_constant_defined','MTL_FC_INIT','%study.fc'])
    n=max(map(int,re.findall(r'^!(\d+) = ',t,re.M)))+1
    decl=initializer+' = internal addrspace(2) externally_initialized constant i32 undef, section "air.fc_initializer", align 4'
    probe='declare i1 @air.is_function_constant_defined(i8 addrspace(2)* nocapture) nounwind readnone'
    t=once(t,'\ndefine void @main(',f'\n{decl}\n{probe}\n\ndefine void @main(')
    t+=f'\n!air.function_constants = !{{!{n}}}\n!{n} = !{{i32 addrspace(2)* {initializer}, !"uint", !"layoutBits", i32 42, i1 false}}\n'
    return t
def replace_decisions(t,items,order):
    assert 1<=len(order)<=31 and len(set(order))==len(order)
    start=module_header(t)
    lines=start.splitlines()
    plan={}
    for j,(branch,test,kind,loc) in enumerate(items):
        condition,yes,no=branch
        old=f'  br i1 {condition}, label {yes}, label {no}'
        assert old not in plan
        assert test in ('sgt','slt') and kind in ('read','write')
        name='%study.fc.'+str(j)+'.'
        select='eq' if test=='sgt' else 'ne'
        bit=1<<order.index(loc)
        body=f'''  {name}present = call i1 @air.is_function_constant_defined(i8 addrspace(2)* bitcast (i32 addrspace(2)* {initializer} to i8 addrspace(2)*))
  {name}key = load i32, i32 addrspace(2)* {initializer}, align 4
  {name}part = and i32 {name}key, {bit}
  {name}fixed = icmp {select} i32 {name}part, 0
  {name}value = select i1 {name}present, i1 {name}fixed, i1 {condition}
  br i1 {name}value, label {yes}, label {no}'''
        plan[old]=body
    for j,v in enumerate(lines):
        if v in plan:lines[j]=plan.pop(v)
    assert not plan,list(plan)[:1]
    return '\n'.join(lines)+'\n'
def package(task,p,parent,text):
    original=parent.read_bytes()
    assert public(original)==empty
    assign(task,p.with_suffix('.input.ll'),text)
    if '!llvm.module.flags' not in text:
        assert 'direct' in p.name
        y=root/'air/scripts'
        out=sp.run([y/'py',y/'fc_direct.py',p.with_suffix('.input.ll')],capture_output=True)
        if out.returncode:print(out.stderr[-450:])
        out.check_returncode()
        bc=lp.word(out.stdout)
        final=out.stderr.decode()
    else:
        bc=assemble(text)
        final=lp.typed(bc)
    assign(task,p,change(pack(original,bc),tag()))
    binary=p.read_bytes()
    assert public(binary)==tag() and unwrap(binary)==bc
    assign(task,p.with_suffix('.final.ll'),final)
    return final
def filename(h,stage,trace):
    return fc/(h+'-'+stage+('-trace' if trace else '')+'.metallib')
def gather(task,h):
    mx.verify_ir('audit',h)
    mx.diagnostics('audit',h)
    data=[];proof=[]
    for stage in mx.compilers:
        parent=mx.member(h,stage,-1)
        t=mx.basic_ir(parent,stage)
        p=vp.Proof(t)
        items=[]
        for branch,test,op,loc,why in p.pairs():
            assert why=='ok' and op[0]=='read'
            items.append((branch,test,op[0],loc))
            proof.append([stage,*branch,test,*op,*loc])
        order=[(5,32),(4,160)]
        assert [it[-1]for it in items]==[order[0],order[1],order[1]]
        for b in range(4):
            assert mx.contract(h,b)==sorted((*v,(b>>index)&1)for index,v in enumerate(order))
        for trace in [0,1]:
            q=filename(h,stage,trace)
            if trace:
                srcp=mx.diagnostic(h,stage,-1)
                before=srcp.with_suffix('.ll').read_text()
            else:srcp=parent;before=t
            edited=replace_decisions(before,items,order)
            after=package(task,q,srcp,edited)
            assert mx.read_order(after)==mx.read_order(before)
            assert len(re.findall(r'call i1 @air.is_function_constant_defined\(',after))==len(items)
            assert mx.detail(before)[:7]==mx.detail(after)[:7]
            data.append([h,stage,trace,sha(srcp),sha(q),sha(q.with_suffix('.input.ll')),sha(q.with_suffix('.final.ll')),
                         len(items),len(order),srcp.stat().st_size,q.stat().st_size])
            print(h[:4],stage,trace,*data[-1][-4:],flush=True)
    save(logs/(h+'-plan.csv'),'stage condition yes no test operation element mode root bias',proof,task)
    save(logs/(h+'-lib.csv'),'hash stage trace original lib input final sites bits old new',data,task)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    for h in mx.subset(ids):gather(task,h)
