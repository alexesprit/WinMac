"""Compile ordinary source only. Vary loop depth and body length independently."""
from operands import *
from distance import offsets,signature

def cases(batch):
    sizes={'short':range(1,20),'long':[23,31,47,79,113,191,317,509,641,997],
           'nested':[1,4,8,12,24,29,66,93,127],'verylong':[1531,2241,3317]}[batch]
    for n in sizes:
        nested=batch=='nested'
        # A bounded nonlinear recurrence in modular arithmetic. Stop optimizers
        # from folding equivalent repetitions into a single addition.
        words=[(24593+j*479,1+7*j%25) for j in range(n)]
        body='\n'.join(f'z = rotate(z ^ ({t}u+v),uint({r}))+s;' for t,r in words)
        inner=f'\n#pragma clang loop unroll(disable)\nfor (uint s=0;s<(u&3u);++s){{ {body} }}\n'
        if nested:
            inner=f'\n#pragma clang loop unroll(disable)\nfor (uint h0=0;h0<(v&3u);++h0){{{inner} z^=(h0+u);}}\n'
        source='uint z=as_type<uint>(c);'+inner+'out[8*i]=z;'
        def expect(i,a,b,c,words=words,nested=nested):
            u=int(a);v=int(b);z=bits(c)
            for h0 in range(v&3 if nested else 1):
                for s in range(u&3):
                    for t,r in words:
                        x=z^(t+v)
                        z=(((x<<r)|(x>>(32-r)))+s)&0xffffffff
                if nested:z^=h0+u
            return [z]
        yield 'distance_'+batch+str(n),source,expect

def inspect(batch):
    trial='distance-'+batch
    with (base/'raw'/(trial+'-edges.csv')).open('w',buffering=1) as fp:
        log=csv.writer(fp)
        log.writerow('case size pc raw displacement target prev next'.split())
        for name,_,fn in cases(batch):
            p=out/(name+'.lanes.out')
            if not p.exists():continue
            b=raw(name)
            assert outputs(fn,datasets['lanes'])==p.read_bytes()
            rows=signature(b)
            print(name,len(b),[(pc,end,prev if pc>end else nxt) for pc,end,prev,nxt in rows])
            for pc,end,prev,nxt in rows:log.writerow([name,len(b),pc,b[pc:pc+10].hex(),end-pc,end,prev,nxt])
if __name__=='__main__':
    for batch in sys.argv[2:]:
        if sys.argv[1]=='run':generate(cases(batch),('lanes',),'distance-'+batch)
        inspect(batch)
