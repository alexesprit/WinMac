"""Build matched early variants. Instrument only disposable diagnostic libraries."""
from mix_probe import *
import inspect
def subset(choices):
    hs=[h for h in full if h[:4] in (choices or [primary[:4]])]
    assert len(hs)==(len(choices) or 1)
    return hs
def mode(bits):return 'both' if bits==3 else 'mix-'+line(bits)
def member(h,stage,bits):
    return source(h,stage+'-base') if bits==-1 else library(h,stage,'off',mode(bits))
def contract(h,bits):
    name=stem(h,'off',mode(bits))
    actual=sorted((int(x),int(d),int(t))for x,d,t in re.findall(
        r'^view key (\d+) (-?\d+) ([01])$',(logs/(name+'.log')).read_text(),re.M))
    assert actual==[(4,160,bits>>1),(5,32,bits&1)]
    return actual
def emission(task,h):
    ready('audit',h)
    data=[]
    for b in range(4):
        snap=logs/(h+'-mix-'+line(b)+'.snapshot')
        p,t,hits,plan,same=emit(task if b!=3 else 'audit',h,'both','off',snap,snap,'key-'+mode(b))
        assert not same and plan==[(3,3,2)]
        assert [(k,r,d)for _,k,r,d in hits]==[('read',5,32),('read',4,160),('read',4,160)]
        f=(1-(b&1))+2*(1-(b>>1))
        assert calls(p)==[f,3-f,0,0]
        if b==3:assert snap.read_bytes()==(logs/(h+'-gather.snapshot')).read_bytes()
        data.append([b,sha(snap),sha(p),sha(p.with_suffix('.ssa')),f,3-f,json.dumps(contract(h,b))])
    write(rawmix/(h+'-emit.csv'),'bits snapshot dxil ssa float integer origins',data,task)
def basic_ir(p,stage):
    path=p.with_name(p.stem+('-typed.original.ll'if stage=='msc' else '-final.ll'))
    return path.read_text()
def read_order(text):
    return [int('s.v4i32' in row) for row in text.splitlines() if ' call ' in row and '@air.read_texture_buffer_1d.' in row]
def verify_ir(task,h):
    data=[]
    for b in [-1,0,1,2,3]:
        expected=([0,1]*3 if b==-1 else [b&1,b>>1,b>>1])
        dx=parent(h,'off')[0] if b==-1 else art/(stem(h,'off',mode(b))+'.dxil')
        text=dx.with_suffix('.dxil.dis').read_text()
        assert [len(re.findall(r'call [^@\n]*@dx\.op\.bufferLoad\.'+ty+r'\(',text))for ty in ('f32','i32')]==[expected.count(i)for i in range(2)]
        for stage in compilers:
            p=member(h,stage,b)
            t=basic_ir(p,stage)
            assert read_order(t)==expected,(stage,b,read_order(t))
            assert detail(t)[:2]==[expected.count(i)for i in range(2)]
            data.append([b,stage,sha(p),hashlib.sha256(t.encode()).hexdigest(),*detail(t),json.dumps(expected)])
    write(rawmix/(h+'-ir.csv'),'bits stage lib ir float uint fw iw fence bar branch load store order',data,task)
def insertions():
    # Start with the existing diagnostic. Add a second record for the class
    # load at a fixed displacement. Use the surviving calls of a keyed variant.
    t=inspect.getsource(ft.insertions)
    t=replace(t,'assert len(lines)==6','assert len(lines) in (3,6)')
    t=replace(t,'%ranges, i32 %probe.index\n','''%ranges, i32 %probe.index
  %probe.class = getelementptr <4 x i32>, <4 x i32> addrspace(1)* %probe.out, i32 32768
''')
    t=replace(t,'enumerate(lines[2:])','enumerate(lines)')
    t=replace(t,'assert integer==bool(j%2)','if len(lines)==6:assert integer==bool(j%2)')
    t=replace(t,'        s=model.replace(s,line,line+code.',"""        if j<len(lines)//3:
            code=code.replace('%probe.out','%probe.class').replace('%D.data, i64 3','%D.data, i64 0')
        s=model.replace(s,line,line+code.""")
    ctx=dict(vars(ft))
    exec(compile(t,'<expanded family diagnostic>','exec'),ctx)
    return t,ctx['insertions']
def diagnostic(h,stage,b):
    return mix/(h+'-'+stage+'-'+('base' if b==-1 else line(b))+'.metallib')
def diagnostics(task,h):
    verify_ir('audit',h)
    t,generate=insertions()
    files(task,{mix/'insert.py':t})
    data=[]
    for stage in compilers:
        for b in [-1,0,1,2,3]:
            p=member(h,stage,b)
            text=basic_ir(p,stage)
            variants=generate(text,stage)
            assert read_order(text)==read_order(variants)
            n=6 if b==-1 else 3
            assert variants.count('i32> addrspace(1)* %probe.class, align 16')==2*n//3
            assert variants.count('i32> addrspace(1)* %probe.out, align 16')==4*n//3
            assert variants.count('!"air.location_index", i32 3,')==1
            fn=bind(ft.compile_air,fa=mix,lib=lambda h,stage:p)
            q=diagnostic(h,stage,b)
            out=fn(h,stage,variants,q.stem,'build' if task=='run' else 'audit')
            assert q==out
            data.append([stage,b,sha(p),sha(q),sha(q.with_suffix('.ll'))])
            print(h[:4],stage,b,sha(q)[:16],flush=True)
    write(rawmix/(h+'-trace.csv'),'stage bits parent lib air',data,task)
def capture_all(task,h):
    fn=bind(lp.ac.archive,logs=rawmix)
    data=[]
    for stage in compilers:
        for b in [-1,0,1,2,3]:
            for diag in (0,1):
                p=(diagnostic if diag else member)(h,stage,b)
                if diag or b not in (-1,3):
                    stats=fn(task,p,['8','4','1'])
                    assert stats[1:3]==[32,0]
                else:
                    assert pg.ac.u.native_path(p).read_bytes()==pg.sections(p)['main']
                props=pg.examine(p,pg.sections(member(h,stage,-1)))[:-1]
                data.append([stage,b,diag,sha(p),sha(Path(str(p)+'.archive')),sha(pg.ac.u.native_path(p)),*props])
                print(h[:4],stage,b,diag,*props[4:10],flush=True)
    write(rawmix/(h+'-native.csv'),'stage bits diag lib archive main same_main same_pre same_md same_reloc bytes prefix f0 f1 f3 f14 fives md',data,task)
if __name__=='__main__':
    task,action,*ids=sys.argv[1:]
    hs=subset(ids)
    assert task in ('run','audit')
    if action=='native' and task=='run':held=combo.lock()
    if action in compilers:route(task,action,[stem(h,'off',mode(b)) for h in hs for b in range(3)])
    else:
        for h in hs:
            if action=='emit':emission(task,h)
            elif action=='check':verify_ir(task,h)
            elif action=='trace':diagnostics(task,h)
            elif action=='native':capture_all(task,h)
            else:raise ValueError(action)
