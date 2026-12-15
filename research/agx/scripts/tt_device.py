"""Load pre-existing archives, without creating or modifying any pipeline archive."""
from cohort import *
import deep_device as f
from functools import lru_cache
import shutil,types,statistics
e=a/'tt';l=r/'tt'
lib=file(focus,'.metallib')
rt=Path(str(lib)+'.archive');uf=a/'9a6e-unfixed.metallib.archive'
src=a/'cross'/(focus+'-g17s.gpu')
refs={1:dict(runtime=rt,thin=e/'fixed.gpu',restored=e/'restored.gpu'),
      0:dict(runtime=uf,thin=src,packed=e/'resolve.archive',exported=e/'exported.gpu')}
def host(fixed):
    text=(f.deep/'timer.mm').read_text()
    old='studyArchive(dev,d,path);'
    assert text.count(old)==1
    text=text.replace('#include "../../replay/src/archive.h"','')
    if not fixed:text=text.replace('d.requiredThreadsPerThreadgroup=shape;','')
    assert text.count('d.requiredThreadsPerThreadgroup=shape;')==fixed
    return text.replace(old,'''auto ad=[MTLBinaryArchiveDescriptor new];
        ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
        auto saved=[dev newBinaryArchiveWithDescriptor:ad error:&error];
        check(saved!=nil,error);d.binaryArchives=@[saved];''')
def build():
    for fixed in (0,1):
        p=e/f'time{fixed}.mm'
        p.write_text(host(fixed))
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-I',f.rt,'-I',f.dest,
                '-framework','Foundation','-framework','Metal','-DWHOLE_COUNTERS',p,'-o',p.with_suffix('')],check=True)
@lru_cache(None)
def admit(m):
    t=f.tag(m,256)
    assert f.cfg(t)==f.recipe(m) and f.compare(t,256)
    return t
def trial(m,fixed,rev,mode):
    name=f'p{fixed}-{m}-{rev}'
    t=admit(m);source=f.raw/t
    ex=e/f'time{fixed}'
    assert ex.with_suffix('.mm').read_text()==host(fixed)
    assert lib.read_bytes()==(a/'9a6e-unfixed.metallib').read_bytes()
    d=l/name;keys=list(refs[fixed]);limit=10
    if rev:keys.reverse()
    args=[ex,d,f.deep/(focus+'.slots'),'2','256',str(limit)]
    config=source/'input.cfg'
    inputs=[ex,args[2],config,f.rt/'deep_inputs.hpp',source/'ref-294.bin']
    if mode=='run' and not d.exists():
        d.mkdir()
        (l/t).mkdir(exist_ok=True)
        shutil.copyfile(source/'ref-294.bin',l/t/'ref-294.bin')
        for k in keys:
            path=d/(k+'.metallib');shutil.copyfile(lib,path)
            arc=Path(str(path)+'.archive')
            shutil.copyfile(refs[fixed][k],arc)
            inputs.extend([path,arc])
            args.append(path)
        meta=dict(args=list(map(str,args)),inputs={str(p):sha(p) for p in inputs},keys=keys,cpu=t,n=256,reps=limit,timer=True)
        (d/'run.json').write_text(json.dumps(meta,indent=2))
        with (d/'device.csv').open('w') as log,(d/'device.log').open('w') as err:
            sp.run(args,stdout=log,stderr=err,env=dict(os.environ,DEEP_CFG=str(config)),check=True,timeout=90)
        with (d/'extract.log').open('w') as log:sp.run([root/'agx/scripts/extract',*sorted(d.glob('*.archive'))],stdout=log,stderr=log,check=True)
    assert sha(source/'ref-294.bin')==sha(l/t/'ref-294.bin')
    meta=json.loads((d/'run.json').read_text())
    assert meta['keys']==keys and meta['reps']==limit and meta['cpu']==t
    check=types.FunctionType(f.inspect_run.__code__,dict(f.inspect_run.__globals__,raw=l,paths={}))
    report=check(name,True)
    values=rows(d/'device.csv')
    times={k:[float(v['us']) for v in values if int(v['trial']) and int(v['index'])==i] for i,k in enumerate(keys)}
    results=[]
    for i,k in enumerate(keys):
        path=d/(k+'.metallib')
        arc=Path(str(path)+'.archive')
        assert sha(path)==sha(lib) and sha(arc)==sha(refs[fixed][k])
        origin=rt.with_suffix('.archive.bin') if k=='runtime' else src.with_suffix('.bin')
        assert report[i][8]==sha(origin)
        assert len(times[k])==limit
        rel=statistics.median(100*(i0/i1-1) for i0,i1 in zip(times[k],times['runtime']))
        results.append([name,m,fixed,rev,k,limit,report[i][3],round(statistics.median(times[k]),3),round(rel,2),
                        report[i][6],report[i][8],sha(arc)])
    return results
def main(mode):
    assert sha(rt.with_suffix('.archive.bin'))!=sha(src.with_suffix('.bin'))
    f.check_layout()
    result=[]
    for m in [1,5,2,3,4]:
        for rev in range(2 if m in [1,5] else 1):
            for fixed in (1,0):result.extend(trial(m,fixed,rev,mode))
    save(l/'device.csv','name case fixed reverse build samples errors us paired output main archive',result,mode)
    print(len(result),'outputs',sum(t[6] for t in result),'errors')
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:main(sys.argv[1])
