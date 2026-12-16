"""Recover the rooted vector and Gram DXIL and reuse the PR58 converter in isolation."""
from matrix_inputs import *
from types import FunctionType
import corpus_convert as cc
from container_air import unwrap
gram='ba2ea928faffd2b0'
demand=root/'msc/artifacts/demand-match/target/release/examples/vote_emit'
def compile_programs(task,dest,logs):
    spec={r['hash']:r for r in rows(root/'msc/raw/demand-count.csv')}
    baseline={r['hash']:r for r in rows(cc.record/'programs.csv')}
    existing={r['hash']:r for r in rows(cc.record/'libraries.csv')}
    result=[]
    for h in [gram,*vectors]:
        source=reports/'containers'/(h+'.cdxil')
        for name in (['capture','current']if h==gram else ['current','fp16']):
            p=dest/f'{h}-{name}.dxil'
            if name=='capture':
                assign(task,p,(reports/'dumps'/(h+'.compute.dxil')).read_bytes())
            elif name=='current'and h in baseline:
                original=cc.local/(h+'.dxil')
                lib=original.with_suffix('.metallib')
                assert sha(original)==baseline[h]['dxil']and sha(lib)==existing[h]['library']
                for ext in ('.dxil','.metallib','.dxil.dis','.ll'):
                    assign(task,p.with_suffix(ext),original.with_suffix(ext).read_bytes())
            else:
                exe=demand if name=='fp16'else cc.emit
                env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','RECORD_','WINMAC_'))}
                if name=='fp16':env.update(STUDY_VOTES='2',STUDY_DEMAND='1')
                if task=='run'and not p.exists():
                    with (logs/(p.stem+'.emit')).open('x')as log:
                        sp.run([exe,source,p],env=env,stdout=log,stderr=log,check=True,timeout=90)
                if name=='fp16':assert p.stat().st_size==int(spec[h]['bytes'])
            raw=p.read_bytes()
            assert raw[:4]==b'DXBC' and len(raw)==int.from_bytes(raw[24:28],'little')
            result.append([p.stem,sha(source),len(raw),sha(p)])
    save(logs/'programs.csv','hash input length dxil',result,task)
    save(logs/'tools.csv','name digest',[[str(x),sha(x)]for x in [demand,cc.emit,root/'msc/artifacts/dump',cc.conv,cc.d3d/'libdxcompiler.dylib']],task)
    FunctionType(cc.build.__code__,dict(cc.build.__globals__,local=dest,record=logs))(task)
    return result
def library(task,dest,logs,items):
    table=[]
    for key,_,_,digest in items:
        p=dest/(key+'.dxil');m=p.with_suffix('.metallib');ll=p.with_suffix('.ll');dx=p.with_suffix('.dxil.dis')
        if task=='run'and not dx.exists():
            sp.run([root/'msc/artifacts/dump',p],check=True,cwd=dest,
                env=dict(os.environ,DXC_LIB=str(cc.d3d/'libdxcompiler.dylib')))
        if task=='run'and not m.exists():
            prior=next((dest/(q[0]+'.metallib')for q in items if q[-1]==digest and (dest/(q[0]+'.metallib')).exists()),None)
            if prior:assign(task,m,prior.read_bytes())
            else:
                with (logs/(key+'.msc')).open('x')as log:
                    sp.run([dest/'convert',m],cwd=dest,input=p.read_bytes(),env=dict(os.environ,WINMAC_MSC_LIB=str(cc.conv)),stdout=log,stderr=log,check=True,timeout=180)
        bc=unwrap(m.read_bytes())
        if task=='run'and not ll.exists():
            text=sp.check_output([root/'air/scripts/py','-c','import sys,llvmlite.binding as ll;m=ll.parse_bitcode(sys.stdin.buffer.read());m.verify();print(m)'],input=bc)
            assign(task,ll,text)
        s=ll.read_text();info=dx.read_text()
        assert 'define void @main('in s
        details=[key,sha(m),sha(ll),sha(dx),hashlib.sha256(bc).hexdigest(),info.count('call float @dx.op.tertiary.f32(i32 46,'),
                 sum('call 'in x and '@air.fma.f32('in x for x in s.splitlines()),
                 sum('call 'in x and '@llvm.fma.f32('in x for x in s.splitlines()),
                 s.count(' fmul '),s.count(' fadd '),s.count('fptrunc ')]
        table.append(details)
        print(key,details[5:],flush=True)
    save(logs/'libraries.csv','input lib ll dis bc mad air_fma llvm_fma mul add trunc',table,task)
def setup(task,tag,phase):
    dest=data/tag;logs=raw/tag
    if task=='run':
        for p in (dest,logs):p.mkdir(exist_ok=True)
    items=compile_programs(task,dest,logs)
    if phase=='libraries':library(task,dest,logs,items)
if __name__=='__main__':
    task,tag,phase=sys.argv[1:];locations(task)
    setup(task,tag,phase)
