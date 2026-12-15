"""Manual match on the exact direct-AIR counterpart of the last MSC site."""
from typed_mix import *
from typed_device import run7,check7,fields,libraries
import resolve_observe as observe
variants=dict(libraries,**{k:space/(k+'.metallib') for k in ('repacked','own')})
def prepare():
    s=observe.code('direct')
    assert s.count('@air.simd_or.u.i32(')==15
    observe.emit('direct',s,space/'repacked')
    for dst,op,src in [(78399,'or',78396),(78401,'or',78396),(78440,'broadcast_first',78406)]:
        q=f'  %v{dst} = call i32 @air.simd_{op}.u.i32(i32 %v{src})\n'
        assert s.count(q)==1
        s=s.replace(q,f'  %v{dst} = or i32 %v{src}, 0\n')
    assert s.count('@air.simd_or.u.i32(')==13
    observe.emit('direct',s,space/'own')
    print('repacked library identity',sha(variants['direct'])==sha(variants['repacked']))
def check_mix(t,key,n=256,strict=True):
    rows=check7(t,strict)
    assert {r[1] for r in rows}==set(variants)
    d=save/t
    assert json.loads((d/'run.json').read_text())['proof']==verify_both(key,n)
    by={r[1]:r for r in rows}
    assert by['direct'][12]==by['repacked'][12]
    for k in variants:assert sha(variants[k])==sha(d/(k+'.metallib'))
    return rows
def compare_device(way,keys):
    rows=[]
    for key in keys or targets:
        t='full-'+key
        if way=='run' and not (save/t).exists():
            run7(t,key,256,admission=verify_both,pool=variants,strict=False)
        with redirect_stdout(io.StringIO()):data=check_mix(t,key,strict=way=='audit')
        print(key,[(row[1],row[5],row[8]) for row in data],len(set(q[10] for q in data)),flush=True)
        rows.extend(data)
    if not keys:
        with (save/'heterogeneous.csv').open('w') as f:
            w=csv.writer(f);w.writerow(fields[:14]);w.writerows(rows)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:compare_device(sys.argv[1],sys.argv[2:])
