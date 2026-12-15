"""Read actual constructor output and retain the oracle that admits each complete dispatch."""
from view_proof import *
import loop_panel as lp
import expand_device as ed
import os
from types import FunctionType
from statistics import median
rt=root/'rt/artifacts'
inputs=rt/'siblings';probe=dest/'guard'
labels0=['lit-uneven','late-uneven','lit.fade.4']
compilers=['msc','direct']
def stems(h):
    parent=dest/h
    return parent,log/h
def build_guard(task):
    files=[root/'air/src/view_guard.cpp',rt/'nested/typed_inputs.hpp',rt/'resolve/resolve_types.hpp']
    assert sha(files[1])==sha(inputs/'typed_inputs.hpp')
    if task=='run' and not probe.exists():
        sp.run(['xcrun','clang++','-std=c++17','-O2','-I'+str(rt/'nested'),'-I'+str(rt/'resolve'),files[0],'-o',probe],check=True)
    write(log/'guard.csv','source input types exe',[[sha(p) for p in [*files,probe]]],task)
def guard(task,h,names=labels0):
    assert h in lp.targets
    a,r=stems(h)
    for f in [a,r,r/'guard']:
        if task=='run':f.mkdir(exist_ok=True)
    setup=[];paths=[];layout=inputs/(h+'.slots')
    for label in names:
        for n in (1,256):
            refs=ed.fetch(task,h,label,n,r/'guard')
            path=r/'guard'/refs[0]/'input.cfg'
            paths.append(path)
            setup.append([h,label,n,refs[0],sha(path),sha(layout),*refs[8:10]])
    saved=r/'commands.csv'
    write(saved,'hash case groups source config slots ref290 ref292',setup,task)
    fname=r/'inputs.txt'
    if task=='run' and not fname.exists():
        b=sp.check_output([probe,layout,*paths],timeout=60)
        fname.write_bytes(b)
    else:assert fname.read_bytes()==sp.check_output([probe,layout,*paths],timeout=60)
    bounds=[]
    for raw in fname.read_text().splitlines():
        j,slot,tag,words,base0,base1=map(int,raw.split(','))
        assert (tag>>31,base0,base1)==(1,16,272) and words>0
        bounds.append([setup[j][1],setup[j][2],slot,tag,words,base0,base1])
    write(r/'views.csv','case groups slot tag words root4 root5',bounds,task)
    common=None
    for item in setup:
        signature={(slot,tag,words) for label,n,slot,tag,words,_,_ in bounds if item[1:3]==[label,n]}
        if common is None:common=signature
        assert common==signature
    assert common
    print(h,'fixtures',len(paths),'typed',len(common),flush=True)
def source(h,stage):
    lib=lp.pd.ss.paths(h,stage,'stock')
    if stage=='msc':p=stems(h)[0]/'msc.ll'
    else:p=lib.parent/(h+'-rt-final.ll')
    return lib,p
def contract(h):
    data=rows(stems(h)[1]/'views.csv')
    assert {int(r['root4']) for r in data}=={16} and {int(r['root5']) for r in data}=={272}
    slots={int(r['slot']) for r in data}
    assert all(int(v['tag'])>>31 and int(v['words'])>0 for v in data)
    return {4:16,5:272},slots
def choose(h,t,scope='all'):
    roots,slots=contract(h)
    p=Proof(t);seen=set();choices=[]
    for k,test,a,where,why in p.pairs():
        if why!='ok':continue
        slot=evaluate(where,roots)
        require(slot in slots,'unknown view')
        kind,element,mode=a
        assert mode in ('0','3')
        if kind=='write':assert slot in (290,292) and mode=='3'
        assert k not in seen and p.branch.count(k)==1
        seen.add(k)
        if scope not in (kind,'all'):continue
        choices.append((k,test,kind,mode,where,slot,element))
    return choices
def proof_table(task,h):
    data=[];sig=None
    for stage in compilers:
        lib,ll=source(h,stage)
        if stage=='msc':
            text=lp.typed(lp.unwrap(lib.read_bytes()))
            prev=(lib.parent/(h+'-typed.original.ll')).read_text()
            assert Proof(text).body==Proof(prev).body
            if task=='run' and not ll.exists():ll.write_text(text)
            assert ll.read_text()==text
        t=ll.read_text()
        items=choose(h,t)
        fp=Counter((k,m,where,i)for _,_,k,m,where,i,_ in items)
        if sig is None:sig=fp
        assert fp==sig and items
        print(h,stage,len(items),Counter(v[2] for v in items),sorted({v[5] for v in items}),flush=True)
        ids=[sha(lib),sha(ll)]
        for k,test,op,mode,where,slot,element in items:
            data.append([stage,*ids,k,test,op,mode,*where,slot,element])
    write(stems(h)[1]/'matches.csv','stage lib text key test op mode root bias slot element',data,task)
def target_set(name):
    if name=='pilot':return lp.targets[:1]
    if name=='panel':return lp.targets
    if name=='rest':return lp.targets[1:]
    assert name in lp.targets
    return [name]
if __name__=='__main__':
    task,subset=sys.argv[1:];assert task in ('run','audit')
    build_guard(task)
    for h in target_set(subset):
        guard(task,h);proof_table(task,h)
