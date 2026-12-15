"""Dispatch-only Metal capture of our typed sampler kernel. Keep strict loading explicit."""
from sampler_cross_ids import *
import os
worktrace=folder/'traces'
rtrace=raw/'traces'
for p in worktrace,rtrace:p.mkdir(exist_ok=True)
def hostcapture(strategy):
    assert strategy in ['strict','plain','fresh']
    return worktrace/strategy
def setup_capture(task,strategy):
    exe=hostcapture(strategy);src=exe.with_suffix('.m')
    code=staged('heap').with_suffix('.m').read_text()
    start=code.index('        MTLCaptureManager *capture')
    end=code.index('        if(stage==4)')
    chunk=code[start:end]
    code=code[:start]+code[end:]
    code=code.replace('        assert(argc==6);','        assert(argc==7);')
    start=code.index('        for(int t=0;t<2;t++){')
    code=code[:start]+chunk+code[start:]
    pos=code.rindex('        }\n    }\n}')
    code=code[:pos]+'        }\n        [capture stopCapture];\n    }\n}\n'
    choice='MTLPipelineOptionNone' if strategy=='plain' else 'MTLPipelineOptionFailOnBinaryArchiveMiss'
    code=code.replace('(argc == 7 ? MTLPipelineOptionNone : MTLPipelineOptionFailOnBinaryArchiveMiss)',choice)
    if strategy=='fresh':
        code=code.replace('BOOL load = YES;','BOOL load = NO;').replace('if (!load && argc != 7)','if (!load)')
    if strategy=='plain':
        code=code[:code.index('        BOOL load = YES;')]+code[code.index('        id<MTLCommandQueue> queue'):]
    if task=='run' and not exe.exists():
        src.write_text(code)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
    assert code==src.read_text()
    save(rtrace/(strategy+'-host.csv'),'mode source exe',[[strategy,sha(src),sha(exe)]],task)
def inspect(task,strategy,n):
    swap=strategy=='swap'
    key=f'{strategy}-{n}'
    if swap:strategy='strict'
    t=worktrace/(key+'.gputrace')
    tags=['en','rl'];lib=samples/(case('heap',tags)+'.metallib')
    arc=(worktrace/(key+'.archive')) if strategy=='fresh' else lib.with_suffix('.archive')
    if swap:
        _,_,arc,tags=perturb('audit','heap',0,3)
    log=rtrace/(key+'.log');out=rtrace/(key+'.out');stamp=rtrace/(key+'.json')
    cmd=[str(v) for v in [hostcapture(strategy),lib,'test',n,arc,'load-4',t]]
    if task=='run' and not stamp.exists():
        assert not t.exists()
        p=sp.run(cmd,capture_output=True,env=dict(os.environ,MTL_CAPTURE_ENABLED='1'),timeout=100)
        log.write_bytes(p.stderr);out.write_bytes(p.stdout)
        stamp.write_text(json.dumps(dict(status=p.returncode,cmd=cmd,log=sha(log),out=sha(out)),indent=1))
    meta=json.loads(stamp.read_text())
    assert meta['cmd']==cmd and sha(log)==meta['log'] and sha(out)==meta['out']
    if meta['status']:
        print(key,'failed',log.read_text()[-304:]);return
    assert t.exists() and t.is_dir()
    def simulated(*args):return 0,out.read_bytes(),log.read_text()
    use=FunctionType(observe.__code__,dict(vars(original),execute=simulated))
    r=use(task,key,'heap',n,'load-4',lib,arc,tags,shader_values('heap',tags)[1])
    assert r[10]==1
    if strategy=='fresh' and task=='run' and not arc.with_suffix('.obj').exists():extract(arc)
    files=sorted(v for v in t.rglob('*') if v.is_file())
    save(rtrace/(key+'-files.csv'),'file bytes sha',[[str(p.relative_to(t)),p.stat().st_size,sha(p)] for p in files],task)
    save(rtrace/(key+'-output.csv'),columns,[r],task)
    print(key,'ids',r[7],len(files),'files',sum(p.stat().st_size for p in files),'bytes',flush=True)
if __name__=='__main__':
    task,strategy,*steps=sys.argv[1:];assert task in ('run','audit')
    for action in steps:
        if action=='build':setup_capture(task,strategy)
        else:inspect(task,strategy,int(action))
