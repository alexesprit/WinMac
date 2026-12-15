"""Reduction selectors under divergence, plus explicit or preserved membership."""
from divergence import *
from field_swaps import swap
from archive_ir import ir
def swaps():
    registry={name:f for name,_,f in probes()}
    with (base/'raw/mask-swaps.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('src dst offset from to data hash'.split())
        for row in csv.DictReader((base/'raw/mask-diff.csv').open()):
            x,y=row['base'],row['target']
            if not x.endswith('_sum') or row['delta']=='-':continue
            (i,l,r),=changes(raw(x),raw(y))
            for key in ('scramble','dense'):
                assert outputs(registry[x],datasets[key])!=outputs(registry[y],datasets[key])
                result=swap(x,y,registry[y],'divergent-'+key,{i:255},key)
                w.writerow([x,y,i,l,r,key,result])
def extra():
    for op in ('active','vote','first','leader','sum'):
        for variant in ('explicit','store','also','branch'):
            expr=expressions[op]
            part='(u&1u)!=0'
            if variant=='explicit':
                prepare='uint m=uint(ulong(simd_ballot((u&1u)!=0))); uint first=ctz(m|0x80000000u);'
                explicit=dict(active='m',vote='uint(ulong(simd_ballot((u&9u)==9u)))',first='simd_shuffle(u,ushort(first))',
                              leader='uint(lane==first)',sum='simd_sum((u&1u)?u:0u)')
                body=prepare+f'uint r={explicit[op]};out[8*i]=({part})?r:0xabad1deau;'
            elif variant=='store':body=f'if ({part}) out[8*i]={expr};'
            elif variant=='also':body=f'uint r=0xabad1deau,s=0;if({part}){{r={expr};s=simd_sum(u);}}out[8*i]=r;out[8*i+1]=s;'
            else:body=f'uint r=0xabad1deau;if({part}){{r={expr};for(uint j=0;j<v;++j)r=r*3u+1u;}}out[8*i]=r;'
            def expected(i,a,b,c,op=op,variant=variant,full=False):
                src=patterns[int(c)-11];lo=i&32;lanes=list(range(lo,lo+32))
                members=[j for j in lanes if src[j]&1]
                yes=src[i]&1
                r=value(op,lanes if full else members,i,src) if yes else (0xcccccccc if variant=='store' else 0xabad1dea)
                if variant=='branch' and yes:
                    for _ in range(int(b)):r=(3*r+1)&0xffffffff
                return [r,sum(src[j] for j in members) if yes else 0] if variant=='also' else [r]
            yield 'x_'+variant+'_'+op,body,expected
def run():
    with (base/'raw/mask-context.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('name dataset branch_miss full_miss guards size air_branch hash'.split())
        for n,s,f in extra():
            src=out/(n+'.metal');src.write_text(template.replace('// BODY',s))
            arc=out/(n+'.archive')
            for i,key in enumerate(keys):
                got=sp.check_output([exe,src,'test','0',arc,'load' if i else 'write'],input=packed(key))
                if not i:
                    main=extract(arc)
                    ll=ir(arc)
                (out/(n+'.'+key+'.out')).write_bytes(got)
                def misses(full):
                    want=outputs(lambda *args:f(*args,full=full),datasets[key])
                    return sum(x!=y for x,y in zip(memoryview(want).cast('I'),memoryview(got).cast('I')))
                guards=sum(x!=0xcccccccc for j,x in enumerate(memoryview(got).cast('I')) if j%8>=(2 if '_also_' in n else 1))
                w.writerow([n,key,misses(False),misses(True),guards,len(main),ll.count('  br i1'),hashlib.sha256(got).hexdigest()])
            print(n,flush=True)
if __name__=='__main__':
    if '--swaps' in sys.argv:swaps()
    if '--run' in sys.argv:run()
