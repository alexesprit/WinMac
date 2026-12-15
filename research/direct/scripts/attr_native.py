"""Fix synchronization and call multiset, then compare native code with controls.
Run with air/scripts/py. Independent of upstream replay patches."""
from attr_case import *
fm='reassoc nsz arcp contract afn '
def change(s,table):
    assert attrs(s).keys()==table.keys()
    def edit(m):
        f=m.group(2)
        if f.startswith('llvm.'):return m[0]
        assert f.startswith('air.')
        return m.group(1)+(' '+table[f] if table[f] else '')
    return decl.sub(edit,s)
def without_int(s):
    return re.sub(r'\b(nuw|nsw|exact) ', '',s)
def decorate(s,ref):
    # Admit only callees having a uniform FMF state across every callsite.
    op=re.compile(r'\bcall ([^@\n]*)@([^(\n]+)\(')
    flags={}
    for typ,fn in op.findall(ref):
        b=typ.startswith(fm)
        assert flags.setdefault(fn,b)==b,fn
    def add(m):
        assert fm not in m[0]
        return 'call '+(fm if flags[m[2]] else '')+m[1]+'@'+m[2]+'('
    res=op.sub(add,s)
    assert res.count('call '+fm)==ref.count('call '+fm)
    return res
def comparisons(l,r):
    a,b=read(l),read(r)
    assert calls(a)==calls(b)
    assert not b.count(fm)
    na,nb=attrs(a),attrs(b)
    assert all(not v or (k.startswith('llvm.') and v==na[k]) for k,v in nb.items())
    for tag,orig,source,target in [('left',l,a,na),('right',r,b,nb)]:
        yield tag,orig,None,target
        yield tag+'-control',orig,source,target
    yield 'left-plain',l,change(a,nb),nb
    yield 'right-decl',r,change(b,na),na
    if fm in a:
        yield 'left-strict',l,a.replace(fm,''),na
        yield 'left-strict-plain',l,change(a.replace(fm,''),nb),nb
        c=decorate(b,a)
        yield 'right-permit',r,c,nb
        yield 'right-pair',r,change(c,na),na
    if without_int(a)!=a:
        yield 'left-no-int',l,without_int(a),na
        yield 'left-all',l,change(without_int(a).replace(fm,''),nb),nb

def path(key,tag):return study/key/(tag+'.metallib')
def generate(task,key,tag,p,s,target):
    f=path(key,tag)
    if task=='run':
        f.parent.mkdir(exist_ok=True)
        blob=p.read_bytes()
        if s is not None:blob=pack(blob,assemble(s))
        if f.exists():assert f.read_bytes()==blob
        else:f.write_bytes(blob)
    if s is None:assert sha(f)==sha(p)
    else:assert assemble(s)==unwrap(f.read_bytes())
    view=read(f)
    assert attrs(view)==target
    if s is not None:
        assert calls(view)==calls(s) and view.count(fm)==s.count(fm)
        assert sum(view.count(k+' ') for k in ('nuw','nsw','exact'))==sum(s.count(k+' ') for k in ('nuw','nsw','exact'))
    return [key,tag,sha(p),sha(f),sha_bytes(unwrap(f.read_bytes())),sum(map(bool,target.values())),
            view.count(fm),sum(view.count(k+' ') for k in ('nuw','nsw','exact')),sum(calls(view).values())]
def controls(task,cmp=comparisons,tag='control'):
    data=[]
    for key,geom,l,r in jobs():
        for t,p,s,target in cmp(l,r):
            data.append(generate(task,key,t,p,s,target))
        print(key,len(data),flush=True)
        u.save(logs/(tag+'-'+key+'.csv'),'key variant source lib bc attrs fmf nowrap_exact calls',[v for v in data if v[0]==key],task)
    u.save(logs/(tag+'.csv'),'key variant source lib bc attrs fmf nowrap_exact calls',data,task)
if __name__=='__main__':controls(sys.argv[1])
