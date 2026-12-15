"""Single-kernel function constant control, restricted to local layoutBits uint 42."""
import loop_panel as lp
from loop_panel import root,sha,rows,save
from container_air import get,put,unwrap,pack
from pathlib import Path
import sys,struct,re,hashlib,json,os,subprocess as sp
from types import FunctionType
fc=root/'air/artifacts/constant'
logs=root/'air/raw/constant'
src=root/'air/src'
forms=['optional','round','init','plain','no-tag']
donor=fc/'optional.metallib'
initializer='@_Z10layoutBits.MTL_FC_INIT_42_j'
target='@_ZL10layoutBits'
def assign(task,dst,data):
    if isinstance(data,str):data=data.encode()
    if task=='run' and not dst.exists():dst.write_bytes(data)
    assert dst.read_bytes()==data,dst
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def control(task):
    if task=='run':
        for p in fc,logs:p.mkdir(exist_ok=True)
    obj=fc/'optional.air'
    metal=lp.metal().with_name('metal')
    if task=='run' and not donor.exists():
        sp.run([metal,'-std=metal3.2','-mmacosx-version-min=15.0','-fmodules-cache-path='+str(fc/'modules'),
                '-c','air/src/constant.metal','-o',obj],check=True)
        sp.run([metal.with_name('metallib'),obj,'-o',donor],check=True)
    if task=='run' and not (fc/'host').exists():
        sp.run(['xcrun','clang','-O2','-fobjc-arc',src/'fc_host.m','-framework','Metal','-framework','Foundation','-o',fc/'host'],check=True)
    t=lp.typed(unwrap(donor.read_bytes()))
    assign(task,fc/'optional.final.ll',t)
    save(logs/'compiler.csv','source compiler object donor runner host',[[sha(p)for p in (src/'constant.metal',metal,obj,donor,src/'fc_host.m',fc/'host')]],task)
    return t
def public(b):
    i,n=get(b,40),get(b,48)
    assert i+n==get(b,56)
    return b[i:i+n]
def change(b,tag):
    old=public(b);pos=get(b,40)
    assert old.endswith(b'ENDT') and tag.endswith(b'ENDT')
    total=len(tag)-len(old)
    d=bytearray(b[:pos]+tag+b[pos+len(old):])
    for k in [16,48,56,72]:put(d,k,get(b,k)+total)
    if b'RLST' in b[88:pos]:
        r=b.index(b'RLST',88,pos)+6
        assert get(b,r)==get(b,72)+get(b,80)
        put(d,r,get(b,r)+total)
    assert public(d)==tag and unwrap(d)==unwrap(b)
    return d
def tag():
    record=public(donor.read_bytes())
    assert record==b'\x1b\0\0\0CNST\x11\0\x01\0layoutBits\0\x21\x2a\0\0ENDT'
    return record
empty=b'\x08\0\0\0ENDT'
def assemble(t):
    data=sp.check_output([lp.metal(),'-passes=verify','-o','-','-'],input=t.encode())
    return lp.word(data)
def prepare(task):
    t=control(task)
    original=donor.read_bytes()
    assert public(original)==tag() and change(change(original,empty),tag())==original
    short=t[:t.index('@llvm.global_ctors')]+next(l for l in t.splitlines()if l.startswith(initializer))+'\n\n'+t[t.index('define void @specialized'):]
    short=once(short,target,initializer)
    plain=once(short,'internal addrspace(2) externally_initialized constant','internal addrspace(2) constant')
    data=[]
    for name in forms:
        p=fc/(name+'.metallib')
        if name!='optional':
            text=t if name=='round' else plain if name=='plain' else short
            assign(task,p.with_suffix('.input.ll'),text)
            if name=='plain':
                bad=sp.run([lp.metal(),'-passes=verify','-o','-','-'],input=text.encode(),capture_output=True)
                assert bad.returncode!=0 and b'air.is_function_constant_defined cannot be used' in bad.stderr
                assign(task,logs/'missing-attribute.log',bad.stderr)
                continue
            raw=pack(original,assemble(text))
            if name=='no-tag':raw=change(raw,empty)
            assign(task,p,raw)
            assign(task,p.with_suffix('.final.ll'),lp.typed(unwrap(raw)))
        data.append([name,sha(p),len(p.read_bytes()),len(public(p.read_bytes())),sha(p.with_suffix('.final.ll'))])
        print(name,*data[-1][2:4],flush=True)
    save(logs/'controls.csv','case lib bytes public text',data,task)
def execute(task,name):
    p=fc/(name+'.metallib')
    d=fc/name;log=logs/(name+'.device')
    if task=='run' and not log.exists():
        d.mkdir(exist_ok=True)
        r=sp.run([fc/'host',p,d],capture_output=True,timeout=60)
        assign(task,logs/(name+'.errors'),r.stderr)
        assign(task,log,str(r.returncode)+'\n'+r.stdout.decode())
    status,*out=log.read_text().splitlines()
    print(name,status,out[:2],flush=True)
    if status=='3':
        assert name=='no-tag' and out==['reflect 0 0 0 0']
        return []
    assert status=='0' and out[0]=='reflect 1 42 33 0',out
    if task=='run' and not (logs/(name+'.extract')).exists():
        dump=sp.check_output([root/'agx/scripts/extract',*sorted(d.glob('*.archive'))])
        assign(task,logs/(name+'.extract'),dump)
    result=[]
    for i in range(-1,4):
        s=d/f'case{i}'
        b=s.with_suffix('.out').read_bytes()
        expected=bytes([205])*128+struct.pack('<64I',*(j*7+3 if (i if i>=0 else j)&1 else j^83 for j in range(64)))+bytes([205])*128
        assert b==expected and out[i+2]==f'key {i} different 0 simd 32',(i,name,out)
        obj=lp.ac.u.info(s.with_suffix('.archive.obj'))
        body=s.with_suffix('.archive.bin')
        assert obj['main']==body.read_bytes()
        result.append([name,i,sha(p),sha(s.with_suffix('.out')),sha(s.with_suffix('.archive')),sha(body),len(obj['main']),len(obj['prefix'])])
    return result
def device(task):
    prepare('audit')
    data=[]
    for name in forms:
        if name!='plain':data.extend(execute(task,name))
    save(logs/'device.csv','case key lib output archive main bytes prefix',data,task)
    for i in range(-1,4):
        print(i,'mains',len({v[5] for v in data if v[1]==i}),[v[6] for v in data if v[1]==i],flush=True)
if __name__=='__main__':
    task,action=sys.argv[1:]
    assert task in ('run','audit')and action in ('prepare','device')
    if action=='device' and task=='run':
        import view_combo
        held=view_combo.lock()
    (prepare if action=='prepare' else device)(task)
