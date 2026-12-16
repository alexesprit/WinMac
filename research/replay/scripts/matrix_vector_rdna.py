"""Link four recovered RDNA reductions per program to a finite software model."""
from matrix_inputs import *
def verify_tree(task,dest):
    checked=[]
    for h in [vectors[1],'a26a38d61f256901']:
        log=raw/'vectorTree1'/(h+'.log')
        parts=log.read_text().split('section ')
        assert parts[0]=='native Cs 64\n' and len(parts)==5
        for j,block in enumerate(parts[1:]):
            shapes=[q for q in block.splitlines()if q.startswith('shape ')and 'Half(AddH' in q]
            assert len(shapes)==1 and ', 0, 0)'in shapes[0]
            pairs=[tuple(int(k,16)for k in q.split()[-2:])for q in block.splitlines()if q.startswith('edge AddH ')]
            assert len(pairs)==384
            for stage in range(6):
                w=1<<stage;active=32 if stage==5 else 64
                for lane in range(active):
                    lhs,rhs=pairs[stage*64+lane]
                    shift=lane//(2*w)*(2*w)
                    lo=((1<<w)-1)<<shift
                    assert {lhs,rhs}=={lo,lo<<w}
                # The other 32 final values overlap in the high-half input.
                # They are rejected by half() and do not feed the live result.
                if stage==5:assert all(x==y==0xffffffff00000000 for x,y in pairs[-32:])
                checked.append([h,j,stage,w,active,sha(log)])
    save(dest/'tree.csv','program section stage distance lanes log',checked,task)
def executable(task,tag):
    out=data/tag;logs=raw/tag
    if task=='run':
        for x in (out,logs):x.mkdir(exist_ok=True)
    verify_tree(task,logs)
    pre='#include <stdio.h>\n#include <stdint.h>\n#include <stdlib.h>\n#include <string.h>\n#include <assert.h>\ntypedef _Float16 H;\n'
    body=(src/'matrix_vector_host.inc').read_text().split('static void model')[0]
    dot=(src/'matrix_vector_order.inc').read_text().split('static inline H dot4')[1].split('static void evaluate')[0]
    trim=(src/'matrix_vector_trunc.inc').read_text().split('static inline H rtz')[0]
    f=out/'wave.c';exe=out/'wave'
    assign(task,f,pre+body+'static inline H dot4'+dot+trim+(src/'matrix_vector_rdna.inc').read_text())
    cmd=['xcrun','clang','-O3','-ffp-contract=off',str(f),'-o',str(exe)]
    if task=='run' and not exe.exists():sp.run(cmd,check=True)
    assign(task,logs/'build.json',json.dumps(dict(cmd=cmd,program=sha(f),binary=sha(exe)),indent=2))
    return exe
def compare(task,tag,label):
    exe=executable(task,tag);logs=raw/tag
    p=raw/label/'plan.txt';f=data/label/'records.bin'
    meta=json.loads((raw/label/'inputs.json').read_text())
    nv=len(meta['cmd'])-1
    assert meta['cmd'][1:3]==['current','fp16']
    path=data/tag/(label+'.bin')
    with tempfile.TemporaryDirectory(dir=data/tag)as tmp:
        q=Path(tmp)/'check.bin'
        result=sp.run([exe,p,f,q,str(nv),'256'],check=True,capture_output=True)
        assign(task,path,q.read_bytes())
    assign(task,logs/(label+'.csv'),result.stdout)
    save(logs/(label+'-digests.csv'),'path sha',[[str(x),sha(x)]for x in (p,f,path)],task)
    table=rows(logs/(label+'.csv'))
    for name,condition in [('all',lambda r:True),('fractional ≤128',lambda r:int(r['effective'])<=128 and r['mode'] in ('0','10')),
                          ('fractional >128',lambda r:int(r['effective'])>128 and r['mode'] in ('0','10')),
                          ('subnormal stimulus',lambda r:r['mode']=='7')]:
        sub=[r for r in table if condition(r)]
        if sub:print(name,*[sum(int(r[k])for r in sub)for k in ('n','source','lowhalf','host','high','subnormal','ulp1','sign')],max(float(r['peak'])for r in sub))
if __name__=='__main__':
    task,tag,label=sys.argv[1:];locations(task);compare(task,tag,label)
