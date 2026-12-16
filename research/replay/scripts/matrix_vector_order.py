"""Evaluate ordered 32-lane sum hypotheses on the pilot and view checks."""
from matrix_inputs import *
def execute(task,tag,inputs):
    out=data/tag;logs=raw/tag
    if task=='run':
        for x in (out,logs):x.mkdir(exist_ok=True)
    pre='#include <stdio.h>\n#include <stdint.h>\n#include <stdlib.h>\n#include <string.h>\n#include <assert.h>\ntypedef _Float16 H;\n'
    body=(src/'matrix_vector_host.inc').read_text().split('static void model')[0]
    f=out/'order.c';exe=out/'order'
    assign(task,f,pre+body+(src/'matrix_vector_order.inc').read_text())
    cmd=['xcrun','clang','-O3','-ffp-contract=off',str(f),'-o',str(exe)]
    paths=[p for label in inputs for p in [raw/label/'plan.txt',data/label/'records.bin']]
    if task=='run'and not exe.exists():sp.run(cmd,check=True)
    assign(task,logs/'inputs.json',json.dumps(dict(cmd=cmd,sha={str(p):sha(p)for p in [*paths,f,exe]}),indent=2))
    r=sp.run([exe,*paths],check=True,capture_output=True)
    assign(task,logs/'models.csv',r.stdout)
    results=sorted(rows(logs/'models.csv'),key=lambda q:int(q['errors']))
    assert len(results)==1920
    print(Counter(r['errors']for r in results).most_common(3))
    print('best',sum(r['errors']==results[0]['errors']for r in results))
    for q in results[:3]:print(*q.values())
if __name__=='__main__':
    task,tag,*args=sys.argv[1:];locations(task)
    execute(task,tag,args)
