"""Re-use the standalone exp2 differential, changing only the operand tape."""
import types
from family_exp import *
import whole_exp_gfx as runner
import whole_exp_check as checker
more=expdir/'new';rawmore=expstats/'new'
for p in more,rawmore:p.mkdir(exist_ok=True)
def using(fn,**values):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**values),fn.__name__)
def inputs(mode):
    keys=[int(t['arg']) for t in read(expstats/'unseen.csv')]
    assert len(keys)==len(set(keys))==5965
    old=(runner.d/'input.bin').read_bytes()
    head=b''.join(struct.pack('<IIII',x,x,x,x) for x in keys)
    if mode=='run':(more/'input.bin').write_bytes(head+old[len(head):])
    assert (more/'input.bin').read_bytes()==head+old[len(head):]
    for name in ['measure',*[k+'.metallib' for k in runner.paths]]:
        if mode=='run' and not (more/name).exists():shutil.copy2(runner.d/name,more/name)
        assert sha(more/name)==sha(runner.d/name)
    return keys
def measure(mode):
    keys=inputs(mode)
    if mode=='run' and not (rawmore/'e0').exists():
        using(runner.device,d=more,e=rawmore)('e0')
    readings=using(checker.readout,d=more,e=rawmore)('e0')
    store_table(rawmore/'native.csv','run variant slot library archive native bytes output median_us',readings,mode)
    words=memoryview((rawmore/'e0/1.out').read_bytes()).cast('I')
    previous=memoryview((runner.e/'e0/1.out').read_bytes()).cast('I')
    assert words[4*len(keys):]==previous[4*len(keys):]
    table=dict(struct.iter_unpack('<II',(a/'observed.bin').read_bytes()));deltas=Counter()
    records=[]
    for j,x in enumerate(keys):
        v=words[j*4]
        assert all(t==v for t in words[j*4:j*4+4])
        assert x not in table
        table[x]=v
        ref=checker.reference(x)
        deltas[v-ref]+=1
        records.append([x,ref,v,v-ref])
    store_table(rawmore/'table.csv','arg rne gpu delta',records,mode)
    print('new inputs',len(keys),'steps from nearest',deltas,flush=True)
    payload=b''.join(struct.pack('<II',x,y) for x,y in table.items())
    merged=more/'measured.bin'
    if mode=='run':merged.write_bytes(payload)
    assert merged.read_bytes()==payload
    return merged,table
def apply(mode):
    merged,table=measure(mode)
    assert (expdir/'shadow.cpp').read_text()==code()
    data=[]
    for h,case,mask,private in panels():
        tag=f'grid-{h[:4]}-{case}-{mask}-{private}'
        if h in family[:3]:continue # already covered by the smaller table
        output,hist=using(part,expdir=more)(tag,h,mask,merged,table,mode)
        assert all(x in table for x in hist)
        data.extend(output)
    store_table(rawmore/'results.csv','tag slot site0 site1 site2 distinct calls hits changed before differing nonfinite over_1e4 max_scaled max_abs host msc',data,mode)
if __name__=='__main__':
    if sys.argv[1]=='measure':measure('run')
    else:
        if sys.argv[1]=='run' and not (more/'shadow').exists():shutil.copy2(expdir/'shadow',more/'shadow')
        assert sha(more/'shadow')==sha(expdir/'shadow')
        apply(sys.argv[1])
