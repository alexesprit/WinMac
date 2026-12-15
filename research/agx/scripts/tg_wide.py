"""Where do higher bits go? Initialized rows, no dependence on unspecified data."""
from sync import *
def definitions(rows=16,extra=False):
    assert rows>=16 and rows&(rows-1)==0
    sample=[0,1,32,63,64,128,256,512]+([1024,2048] if rows>=64 else [])
    test=[65,111,129,255,385,511,578,779,1023]+([1123,1987,3189,4095] if rows>=64 else [])
    for store in [False,True]:
        for k in test if extra else sample:
            name=f'twide_{"w" if store else "r"}{rows}_{k}'
            src=f'''threadgroup uint slab[{rows*64}];
            #pragma clang loop unroll(disable)
            for(uint r=0;r<{rows};r++) slab[64*r+i]=as_type<uint>(a)+r;
            threadgroup_barrier(mem_flags::mem_threadgroup);
            '''
            if store:
                src+=f'''if(i==0) slab[{k}]=as_type<uint>(b);
                threadgroup_barrier(mem_flags::mem_threadgroup);
                uint sum=0;
                #pragma clang loop unroll(disable)
                for(uint r=0;r<{rows};r++) sum+=slab[64*r+(i^32)];
                out[8*i]=sum;'''
            else:src+=f'out[8*i]=slab[{k}];'
            def model(i,a,b,c,k=k,store=store):
                data=datasets['whole']
                if not store:return [bits(data[k%64][0])+k//64]
                word=bits(data[i^32][0])
                return [sum(bits(data[0][1]) if 64*r+(i^32)==k else word+r for r in range(rows))]
            yield name,src,model
if __name__=='__main__':
    more='--held' in sys.argv
    rows=int(sys.argv[1])
    label=f'twide{rows}'+('-held' if more else '')
    generate(definitions(rows,more),('whole',),label=label)
    analyze(label)
