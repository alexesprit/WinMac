"""Divergence and reconvergence on two real SIMD32 groups, runtime inputs only."""
from operands import *
from functools import reduce
import operator
patterns=[
    [1+(i*13)%61 for i in range(64)],
    [(i<<3)|(1 if i in (28,44) else 0)|(2 if i>=32 else 0) for i in range(64)],
    [i+1 if i&32 else (i*8|7) for i in range(64)]
]
keys=['scramble','sparse','dense']
for d,k in enumerate(keys):datasets[k]=[(v,2,11+d) for v in patterns[d]]
expressions={
    'active':'uint(ulong(simd_active_threads_mask()))','truth':'uint(ulong(simd_ballot(true)))',
    'vote':'uint(ulong(simd_ballot((u & 8u)!=0)))',
    'first':'simd_broadcast_first(u)','leader':'uint(simd_is_first())',
    'sum':'simd_sum(u)','xor':'simd_xor(u)','or':'simd_or(u)','and':'simd_and(u)',
    'min':'simd_min(u)','max':'simd_max(u)','prefix':'simd_prefix_exclusive_sum(u)',
    'inclusive':'simd_prefix_inclusive_sum(u)',
}
def value(k,lanes,i,src):
    if k in ('active','truth','vote'):
        return sum(1<<(j%32) for j in lanes if k!='vote' or src[j]&8)
    if k=='leader':return int(i==lanes[0])
    if k=='first':return src[lanes[0]]
    if k in ('prefix','inclusive'):return sum(src[j] for j in lanes if j<i+(k=='inclusive'))
    return reduce({'sum':operator.add,'xor':operator.xor,'or':operator.or_,'and':operator.and_,
                   'min':min,'max':max}[k],[src[j] for j in lanes])
def probes():
    for mask in (1,2,4):
        for key,expr in expressions.items():
            def reference(i,a,b,c,key=key,mask=mask):
                src=patterns[int(c)-11]
                if not int(a)&mask:return [0xabad1dea]
                group=i&32
                lanes=[j for j in range(group,group+32) if src[j]&mask]
                return [value(key,lanes,i,src)]
            yield f'd{mask}_{key}',f'uint r=0xabad1deau; if ((u & {mask}u)!=0) r={expr}; out[8*i]=r;',reference
    for k in ('sum','vote','prefix','first'):
        def reference(i,a,b,c,k=k):
            src=patterns[int(c)-11];group=i&32
            lanes=[j for j in range(group,group+32) if src[j]&3==src[i]&3]
            return [value(k,lanes,i,src),0xffffffff]
        body='uint r;'
        # Change the intermediate result of each arm, then undo after joining.
        for group in range(4):
            if group:body+='else '
            if group!=3:body+=f'if((u&3u)=={group}u)'
            body+='{r=('+expressions[k]+f') ^ {group}u;}}'
        body+='out[8*i]=r^(u&3u); out[8*i+1]=uint(ulong(simd_active_threads_mask()));'
        yield 'join_'+k,body,reference
def analysis():
    

    with (base/'raw/mask-diff.csv').open('w') as f:
        w=csv.writer(f);w.writerow('base target width target_width delta'.split())
        for mask in (1,2,4):
            for x,y in [('active','truth'),('active','vote'),('sum','prefix'),('sum','inclusive'),('sum','max'),('sum','min'),('sum','and'),('sum','or'),('sum','xor')]:
                p,q=f'd{mask}_'+x,f'd{mask}_'+y
                b,t=raw(p),raw(q)
                w.writerow([p,q,len(b),len(t),' '.join(f'{i}:{l:02x}>{r:02x}' for i,l,r in changes(b,t)) if len(b)==len(t) else '-'])
def diagnostic():
    build()
    for k in keys:(out/(k+'.input')).write_bytes(packed(k))
    with (base/'raw/mask-diagnostic.csv').open('w',buffering=1) as fp:
        log=csv.writer(fp)
        log.writerow('probe data branch_miss full_miss guards first seen wanted other hash'.split())
        for name,source,f in probes():
            (out/(name+'.metal')).write_text(template.replace('// BODY',source))
            arc=out/(name+'.archive')
            for index,d in enumerate(keys):
                got=sp.check_output([exe,out/(name+'.metal'),'test','0',arc,'load' if index else 'write'],input=packed(d))
                if not index:extract(arc)
                (out/(name+'.'+d+'.out')).write_bytes(got)
                src=patterns[index]
                def all_lanes(i,a,b,c):
                    arms=name.startswith('join')
                    if not arms and not (int(a)&int(name[1])):return [0xabad1dea]
                    word=value(name.split('_')[-1],list(range(i&32,(i&32)+32)),i,src)
                    return [word,0xffffffff] if arms else [word]
                real,branch,full=[memoryview(m).cast('I') for m in [got,outputs(f,datasets[d]),outputs(all_lanes,datasets[d])]]
                misses=[i for i in range(512) if real[i]!=branch[i]]
                k=misses[0] if misses else 0
                guards=sum(v!=0xcccccccc for i,v in enumerate(real) if i%8>=(2 if name.startswith('join') else 1))
                log.writerow([name,d,len(misses),sum(x!=y for x,y in zip(real,full)),guards,k,*[f'{v[k]:08x}' for v in (real,branch,full)],hashlib.sha256(got).hexdigest()])
            print(name,len(raw(name)),flush=True)
if __name__=='__main__':
    if '--run' in sys.argv:diagnostic()
    analysis()
