"""Keep the synthetic reduction MTLFunction fixed. Alternate three descriptor keys."""
from tt_cache import *
from nt_flags import compiler
from tt_device import rows
import json
keys=['rsum','rmin','rmax']
def shape_host():
    s=driver()
    return s.replace('            pipeline.binaryArchives',r'''            unsigned kind=getenv("TEST_SHAPES")[j-4]-'0';
            assert(kind<3);
            pipeline.maxTotalThreadsPerThreadgroup=kind?64:0;
            pipeline.requiredThreadsPerThreadgroup=kind==2?MTLSizeMake(64,1,1):MTLSizeMake(0,0,0);
            pipeline.binaryArchives''')
def prepare(mode):
    p=e/'shapes.mm'
    if mode=='build':
        p.write_text(shape_host())
        sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',e/'shapes'],check=True)
    assert p.read_text()==shape_host()
    variants={}
    for idx in range(3):
        script=e/f'shape{idx}.mtlp-json';out=e/f'shape{idx}.gpu'
        if not idx:out=a/'cross/rsum-g17s.gpu'
        else:
            d=dict(compute_function='test',max_total_threads_per_threadgroup=64)
            if idx==2:d['required_threads_per_threadgroup']=[64,1,1]
            cfg=dict(pipelines=dict(compute_pipelines=[d]))
            if mode=='build' and not out.exists():
                script.write_text(json.dumps(cfg))
                assert not compiler(a/'cross/rsum.metallib',script,out,[],l/f'shape{idx}.log')
                extract(out)
            assert json.loads(script.read_text())==cfg
        src=(dest/'rsum.bin').read_bytes()
        assert out.with_suffix('.bin').read_bytes()==src and out.read_bytes().count(src)==1
        for k in keys:
            donor=(dest/(k+'.bin')).read_bytes()
            assert len(src)==len(donor) and set(i for i,(x,y) in enumerate(zip(src,donor)) if x!=y)<={46}
            path=e/(f'shape{idx}-'+k+'.gpu')
            expected=out.read_bytes().replace(src,donor)
            if mode=='build':path.write_bytes(expected);assert extract(path)==donor
            assert path.read_bytes()==expected and path.with_suffix('.bin').read_bytes()==donor
            variants[idx,k]=path
    return variants
def plan(round):
    return [(i,keys[(i+j+round)%3]) for j in range(3) for i in ([2,1,0] if (round+j)%2 else [0,1,2])]
def run(mode):
    db=prepare(mode)
    if mode=='build':return
    result=[]
    for i in range(3):
        data=plan(i);first={}
        for kind,k in data:first.setdefault(kind,k)
        stem=l/f'shapes{i}'
        stream=stem.with_suffix('.out')
        if mode=='run' and not stream.exists():
            with stream.open('wb') as buf,stem.with_suffix('.log').open('w') as err:
                sp.run([e/'shapes',dest/'rsum.metal','test','0',*[db[t] for t in data]],check=True,timeout=60,stdout=buf,stderr=err,
                      env=dict(os.environ,TEST_SHAPES=''.join(str(kind) for kind,k in data)))
        b=stream.read_bytes()
        assert len(b)==4096*len(data)
        for j,(kind,k) in enumerate(data+data[::-1]):
            got=recognize(b[2048*j:2048*(j+1)])
            result.append([i,j,kind,k,first[kind],got,int(got==k),int(got==first[kind]),int(got==data[0][1]),sha(stream)])
    save(l/'shapes.csv','order dispatch shape donor first_by_shape actual exact first_shape first_process stream',result,mode)
    print(len(result),'exact,per shape,per process',[sum(q[k] for q in result) for k in [6,7,8]])
    path=l/'shape-hits.csv'
    if mode=='run' and not path.exists():
        with path.open('w') as data,(l/'shape-hits.log').open('w') as err:
            sp.run([e/'hit',a/'cross/rsum.metallib','64',*db.values()],check=True,stdout=data,stderr=err,timeout=30)
    results=rows(path)
    for j,row in enumerate(results):
        assert int(row['opened'])==1 and int(row['index'])==j//3 and int(row['descriptor'])==j%3
        assert int(row['hit'])==(j//9==j%3)
    from tt_prepare import check_keys
    check_keys(l/'shape-hits.log',a/'cross/rsum.metallib',[k for k,_ in db])
    groups={}
    for row in result:
        key=(row[0],bool(row[2]))
        assert groups.setdefault(key,row[3])==row[5]
    print(len(results),'strict controls',len(groups),'groups')
if __name__=='__main__':run(sys.argv[1])
