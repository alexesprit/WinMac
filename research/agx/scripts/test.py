from regions import *
from deltas import *
for k in cases:
    hits=[label for _,_,label in regions(raw(k))]
    want=[]
    for p in 'rg':
        if k in [p+op for op in ops.values()]:want=['reduce-'+k[1:]]
        if k==p+'exclusive':want=['exclusive-sum']
        if k.startswith(p+'sh'):want=['lane-'+k[3:]]
        if k.startswith(p+'xor') and k[4:]:want=['xor-mask-'+k[4:]]
    if k.startswith('lane'):want=['lane-'+k[4:]]
    if k.startswith('mask'):want=['xor-mask-'+k[4:]]
    if k.startswith('steps'):want=['tg-barrier']*int(k[5:])
    if k.startswith('tg') or k=='mem_threadgroup':want=['tg-barrier']
    print(k,hits,want,'ok' if hits==want else 'diff')
    assert hits==want,k
for k in range(4):
    labels=[x[2] for x in regions((a/'study/controlled'/f'collectives-{k}.bin').read_bytes())]
    assert ('reduce-max' if k in (1,3) else 'reduce-sum') in labels
    assert 'xor-mask-'+str(2 if k in (1,2) else 1) in labels
