"""Isolate the AS2 to AS1 change from the function memory effect on the same inputs."""
from bank_time import *
import archive_ir
from container_air import unwrap
import ballot
mlib=dest/'lib-probe'
def host_src():
    s=multi.with_suffix('.m').read_text()
    i=s.index('        NSString *source =');j=s.index('        MTLComputePipelineDescriptor *pipeline')
    return s[:i]+'''        id<MTLLibrary> library=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
        check(library != nil, @"read metallib", error);
'''+s[j:]
def build_lib(task):
    f=mlib.with_suffix('.m')
    if task=='run':
        f.write_text(host_src())
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',f,'-o',mlib],check=True)
    assert f.read_text()==host_src()
    save(logs/'bank-lib-host.csv','source program',[[sha(f),sha(mlib)]],task)
metalopt=archive_ir.D/'metal-opt'
def render(bc):
    return sp.check_output([metalopt,'-S','-passes=verify','-o','-','-'],input=bc).decode()
def release(s):
    expr='willreturn writeonly'
    assert s.count(expr)==2
    return s.replace(expr,'willreturn')
def change(s,n):
    t=release(s)
    changed=set()
    def retag(line):
        if line.startswith(('define void @test','!14 = !{void (')):
            line=line.replace('addrspace(2)','addrspace(1)',1)
        elif line.startswith('!17 = !{i32 0, !"air.buffer",'):
            assert '!"air.address_space", i32 2' in line and '!"air.read"' in line
            line=line.replace('!"air.address_space", i32 2','!"air.address_space", i32 1')
        elif 'getelementptr inbounds i32, i32 addrspace(2)* %x,' in line:
            changed.add(line.split()[0])
            line=line.replace('addrspace(2)','addrspace(1)')
        elif '= load i32, i32 addrspace(2)* ' in line and line.split('addrspace(2)* ')[1].split(',')[0] in changed:
            line=line.replace('addrspace(2)','addrspace(1)')
        return line
    y='\n'.join(map(retag,t.splitlines()))+'\n'
    assert len(changed)==n
    return y
def original(task,e):
    p=e.path('metallib')
    if task=='run' and not p.exists():archive_ir.ir(e.path('archive'))
    z=p.read_bytes();s=e.path('ll').read_text()
    assert e.path('archive').read_bytes().count(z)==1 and s==render(unwrap(z))
    return z,s
def variants(n):return ['as2','relax','change','as1']
class Imported(Example):
    def path(self,suffix):return super().path('metallib' if suffix=='metal' else suffix)
def lib_example(n,tag):
    return Imported('uniform-'+str(n)+'-'+tag,'',example(n).readout)
def store(task,n,tag,t,shell):
    p=lib_example(n,tag)
    target=p.path('metallib')
    if task=='run' and not target.exists():
        src=example(n,region='device' if tag=='as1' else 'constant')
        assert src.path('metallib').read_bytes()==shell
        ballot.flat(dest/src.name,dest/p.name,t)
    assert p.path('ll').read_text()==t==render(unwrap(target.read_bytes()))
    assert t.count(' load ')==n+2 and t.count(' mul i32 ')==n and t.count(' xor i32 ')==n+2
    assert t.count('writeonly "air-buffer-no-alias" %out')==1
    return [n,tag,sha(shell),sha(target),sha(p.path('ll')),t.count('willreturn writeonly'),t.count('load i32, i32 addrspace(2)')]
def create(task,nums):
    data=[]
    for n in nums:
        a,source=original(task,example(n))
        b,dref=original(task,example(n,region='device'))
        trans=change(source,n)
        assert trans==dref
        for tag,t in zip(variants(n),[source,release(source),trans,dref]):
            data.append(store(task,n,tag,t,b if tag=='as1' else a))
        print(n,sha(lib_example(n,'change').path('metallib'))==sha(lib_example(n,'as1').path('metallib')),flush=True)
    if nums==primary:save(logs/'bank-transform.csv','count tag shell library text effects loads2',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for key in steps:
        if key=='host':build_lib(task)
        if key=='create':create(task,primary)
