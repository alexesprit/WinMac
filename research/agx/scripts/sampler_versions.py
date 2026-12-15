"""Separate the Metal source version from the minimum target on a fresh archive."""
from sampler_class import *
from types import FunctionType
import shutil
config={'15':'3.2','26':'4.0','compat':'3.2'}
stems=['direct','constant','const-index']
formats=['read','sample-read','en','pixel-n']
def prepare(task):
    source0=[]
    for exe in [tool,indirect]:
        text=FunctionType(air.host_src.__code__,dict(vars(air),multi=exe))()
        p=Path(str(exe)+'-lib.m')
        prog=p.with_suffix('')
        if task=='run' and not prog.exists():
            p.write_text(text)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',prog],check=True)
        assert p.read_text()==text
        source0.append([prog.name,sha(p),sha(prog)])
    save(results/'programs.csv','name source binary',source0,task)
def hostlib(layout):return Path(str(tool if layout=='direct' else indirect)+'-lib')
def build_one(task,key,cmd):
    p=samples/(key+'.metallib');log=results/(key+'.build')
    if task=='run' and not p.exists():
        z=sp.run(cmd+['-o',p],capture_output=True)
        log.write_bytes(z.stdout+z.stderr)
        if z.returncode:print(log.read_text()[:255],file=sys.stderr)
        z.check_returncode()
    t=p.with_suffix('.ll')
    b=air.unwrap(p.read_bytes())
    if task=='run' and not t.exists():t.write_text(air.render(b))
    assert t.read_text()==air.render(b)
    return metadata(t.read_text())
def metadata(t):
    version,=re.findall(r'^!air.version = !\{(!\d+)\}',t,re.M)
    ver,=re.findall('^'+version+r' = !\{i32 (\d+), i32 (\d+), i32 (\d+)\}',t,re.M)
    triple,=re.findall(r'^target triple = "(.+)"',t,re.M)
    return [triple,'.'.join(ver),t.count('call %struct._sampler_t addrspace(2)* @air.get_read_sampler(')]
def build(task):
    data=[]
    metal=Path(shutil.which('metal'))
    for label,version in config.items():
        for layout in stems:
            for method in formats:
                key=f'v{label}-{layout}-{method}'
                source0=samples/f'test-{layout}-{method}.metal'
                target='15.0' if label=='15' else '26.0'
                args=[metal,'-fmodules-cache-path='+str(samples/'modules'),'-std=metal'+version,'-mmacosx-version-min='+target,
                      '-fmetal-math-mode=safe',source0]
                meta=build_one(task,key,args)
                p=samples/(key+'.metallib')
                data.append([label,layout,method,key,*meta,sha(source0),sha(p),sha(p.with_suffix('.ll')),sha(metal)])
                print(key,*meta,flush=True)
    save(results/'versions.csv','version layout method key triple air sampler source lib ir compiler',data,task)
def exercise(task,key,layout,ref,src=None):
    p=samples/(key+'.metallib')
    archive=p.with_suffix('.archive')
    if src is None:src=p
    for k in ('write','load'):
        status,out,log=execute(task,key+'-'+k,[src,'test','0',archive,k],results,hostlib(layout))
        assert not status,log[:344]
        check(out,ref,key)
    if task=='run' and not archive.with_suffix('.obj').exists():extract(archive)
    z=pp.info(archive.with_suffix('.obj'))
    assert archive.read_bytes().count(z['obj'])==1
    records=[[off-len(z['prefix']),bits,symbol.decode(),z['__TEXT'][off:off+12].hex()] for off,bits,symbol in z['relocs']]
    return [key,sha(src),sha(archive),digest(out),len(z['main']),len(z['prefix']),len(records),json.dumps(records),
            *[digest(z[k]) for k in ('main','prefix','__GPU_METADATA','__GPU_LD_MD','obj')]]
schema='key library archive out bytes pre count relocs main prefix md ld obj'
def test(task):
    data=[]
    for r in rows(results/'versions.csv'):
        label,layout,method=[r[x] for x in ('version','layout','method')]
        _,ref=body(layout,method)
        x=exercise(task,r['key'],layout,ref)
        data.append([label,layout,method,*x])
        print(x[0],x[4],x[6],x[8][:6],x[7][:104],flush=True)
    save(results/'versions-native.csv','version layout method '+schema,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'host':prepare,'build':build,'test':test}[step](task)
