"""Test the localized DXIL legacy half conversion following the transpose wave."""
from matrix_inputs import *
def execute(task,tag,inputs):
    out=data/tag;logs=raw/tag
    if task=='run':
        for x in (out,logs):x.mkdir(exist_ok=True)
    pre='#include <stdio.h>\n#include <stdint.h>\n#include <stdlib.h>\n#include <string.h>\n#include <assert.h>\ntypedef _Float16 H;\n'
    body=(src/'matrix_vector_host.inc').read_text().split('static void model')[0]
    dot=(src/'matrix_vector_order.inc').read_text().split('static inline H dot4')[1].split('static void evaluate')[0]
    f=out/'trim.c';exe=out/'trim'
    assign(task,f,pre+body+'static inline H dot4'+dot+(src/'matrix_vector_trunc.inc').read_text())
    cmd=['xcrun','clang','-O3','-ffp-contract=off',str(f),'-o',str(exe)]
    paths=[p for label in inputs for p in [raw/label/'plan.txt',data/label/'records.bin']]
    for label in inputs:assert [k.split('-')[-1]for k in json.loads((raw/label/'inputs.json').read_text())['cmd'][-2:]]==['current','fp16']
    if task=='run' and not exe.exists():sp.run(cmd,check=True)
    assign(task,logs/'inputs.json',json.dumps(dict(cmd=cmd,sha={str(p):sha(p)for p in [*paths,f,exe]}),indent=2))
    r=sp.run([exe,*paths],check=True,capture_output=True)
    assign(task,logs/'models.csv',r.stdout)
    results=rows(logs/'models.csv')
    for col in ('n','rne','trim','rtz','fulltrim','subnormal','order'):
        print(col,sum(int(q[col])for q in results))
    h=vectors[1]
    sources=[]
    for name in ['current','fp16']:
        source=data/'cases1'/(h+'-'+name)
        dx=source.with_suffix('.dxil.dis')
        air=source.with_suffix('.ll')
        lines=dx.read_text().splitlines()
        where=[j for j,t in enumerate(lines)if 'call float @dx.op.waveActiveOp.f32' in t]
        assert len(where)==4 and all('@dx.op.legacyF32ToF16' in lines[j+1] and lines[j].split(' =')[0].strip()+')' in lines[j+1] for j in where)
        lines=air.read_text().splitlines()
        where=[j for j,t in enumerate(lines)if 'call 'in t and '@air.simd_sum.f32(' in t]
        assert len(where)==4
        for j in where:
            region=' '.join(lines[j:j+11])
            assert all(term in region for term in ['fast_clamp','-8192','fptrunc','2139095040'])
        sources.append([name,sha(dx),sha(air),len(where)])
    save(logs/'trace.csv','mode dxil air boundaries',sources,task)
if __name__=='__main__':
    task,tag,*args=sys.argv[1:];locations(task);execute(task,tag,args)
