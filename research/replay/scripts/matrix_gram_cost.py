"""Paid private-panel transfer sensitivity. This is not a BC7 end-to-end timing."""
from matrix_device import *
from matrix_version import version
def run_cost(task,tag,phase):
    out,log=version(task,tag,'26.2','matrix_gram_cost.metal')
    assert sha(src/'matrix_fp32.metal')==next(v for k,v in json.loads((raw/'gram2/build.json').read_text())['inputs'].items()if k.endswith('/matrix_fp32.metal'))
    text=(src/'matrix_lane.m').read_text().split('    MTLComputePipelineDescriptor *d=')[0]
    text=once(text,'#include "archive.h"','#include <math.h>\n#include "'+str(src/'archive.h')+'"')
    f,exe=host(task,tag+'Host',text+(src/'matrix_gram_host.inc').read_text())
    if phase=='build':return
    if task=='run'and not(log/'timing.csv').exists():
        held=view_combo.lock()
        with (log/'timing.csv').open('x')as a,(log/'load.log').open('x')as b:
            sp.run([exe,out/'shader.metallib'],cwd=out,stdout=a,stderr=b,check=True,timeout=90)
    sample=rows(log/'timing.csv')
    assert len(sample)==120
    table=[];control=[]
    for mode in ['0','1']:
        for v,name in enumerate(['mxprivate','mxexchange','sggram','mpgram']):
            block=[q for q in sample if int(q['v'])==v and q['mode']==mode]
            times=[float(q['us'])for q in block if int(q['t'])>=0]
            assert len(times)==(24 if mode=='0'else 0)
            table.append([mode,name,len(times),median(times)if times else '',max(int(q['bad'])for q in block)])
    with (out/'outputs.bin').open('rb')as z:
        for mode in [0,1]:
            for v in range(4):
                words=memoryview(z.read(4*16384*10)).cast('I')
                assert len(words)==163840 and 0xfefefefe not in words
                if not v:ref=words
                dif=sum(a!=b for a,b in zip(ref,words,strict=True))
                assert dif<=table[4*mode+v][-1]
                control.append([mode,v,len(words),dif,hashlib.sha256(words).hexdigest()])
        assert not z.read(1)
    save(log/'summary.csv','gate path trials us max_bad',table,task)
    save(log/'diff.csv','gate id n changed digest',control,task)
    save(log/'hashes.csv','file sha',[[p.name,sha(p)]for p in sorted(out.iterdir())if p.is_file()],task)
    for row in table:print(*row)
if __name__=='__main__':
    task,tag,phase=sys.argv[1:];locations(task);run_cost(task,tag,phase)
