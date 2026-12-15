"""Execute one pristine binary archive per process, per fixture and per descriptor."""
from tt_device import *
import inspect
def case(key,fixed):
    folder=l/'isolated'/key
    folder.mkdir(exist_ok=True,parents=True)
    env=dict(trial.__globals__,refs={fixed:{key:refs[fixed][key]}},l=folder)
    src=inspect.getsource(trial)
    old="rel=statistics.median(100*(i0/i1-1) for i0,i1 in zip(times[k],times['runtime']))"
    assert src.count(old)==1
    exec(src.replace(old,"rel='unpaired'").replace('round(rel,2)','rel'),env)
    return env['trial']
def isolated(mode):
    f.check_layout()
    result=[];seen=set()
    for m in (1,5,2,3,4):
        for fixed in (1,0):
            items=list(refs[fixed])
            if m in (5,3):items.reverse()
            for k in items:
                row,=case(k,fixed)(m,fixed,0,mode)
                q=l/'isolated'/k/row[0]
                meta=json.loads((q/'run.json').read_text())
                assert meta['keys']==[k] and len(meta['args'])==7
                assert not row[6] and row[9]==sha(f.raw/meta['cpu']/'ref-294.bin')
                seen.add(row[-2]);result.append(row)
    assert len(seen)==2 and len(result)==35
    save(l/'isolated.csv','name case fixed reverse build samples errors us pairing output main archive',result,mode)
    print('independent',len(result),sum(q[6] for q in result),'errors')
if __name__=='__main__':isolated(sys.argv[1])
