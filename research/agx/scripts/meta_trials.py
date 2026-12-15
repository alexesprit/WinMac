"""Keep outputs and guards live. Vary one memory or data-flow property at a time."""
from meta import *
types=[('uint',4),('ushort',2),('uchar',1)]
def arrays(quick,holds=None):
    for loc in ['shared','private']:
        for ty,b in types:
            sizes=([64,65,80,128] if loc=='shared' else [5,16,65,128]) if quick else (
                [67,71,127,129,257,3001,4096] if loc=='shared' else [1,2,3,6,9,13,17,20,24,28,32,36,48,63,64,66,79,80,95,96,112,127,129,144,160,192,224,256,257,503,512,1024])
            for count in (holds[loc,ty] if holds else sizes):
                limit=(1<<(8*b))-1
                if loc=='shared':
                    code=f'''threadgroup {ty} slab[{count}];
    slab[({count}u-i)%{count}u]={ty}(x[i]);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    out[8*i]=uint(slab[({count}u-((i+1)&63))%{count}u]);'''
                    def model(i,limit=limit):return val((i+1)&63)&limit
                else:
                    code=f'''thread {ty} slab[{count}];
    #pragma clang loop unroll(disable)
    for(uint j=0;j<{count}u;j++) slab[j]={ty}(x[64*(j&1023u)+i]+j);
    uint p=x[1024+i]%{count}u;
    out[8*i]=uint(slab[p]); out[8*i+1]=uint(slab[({count}-1)-p]);'''
                    def model(i,limit=limit,count=count):
                        p=val(1024+i)%count
                        return [(val(64*(j&1023)+i)+j)&limit for j in [p,count-1-p]]
                yield f'{loc}-{ty}-{count}',kernel(code),model
def pressure(quick,holds=None):
    for ty,b in types[:2]:
        for count in (holds[ty] if holds else [4,32,64,128,160] if quick else [1,2,3,5,6,7,8,12,16,24,31,33,40,48,56,63,65,72,80,88,96,104,112,116,120,121,122,123,124,125,126,127,129,132,136,144,176,192,224,240,248,252,256,260,272,288,320]):
            code='\n'.join(f'{ty} v{j}={ty}(x[{64*j}+i]);' for j in range(count))
            code+='\nthreadgroup_barrier(mem_flags::mem_device);\nuint q=i+12345u;\n'
            code+='\n'.join(f'q=(q^uint(v{j}))*0x01000193u;' for j in reversed(range(count)))
            code+='\nout[8*i]=q;'
            def model(i,count=count,b=b):
                q=i+12345
                for j in reversed(range(count)):q=((q^(val(64*j+i)&((1<<(8*b))-1)))*0x01000193)&0xffffffff
                return q
            yield f'live-{ty}-{count}',kernel(code,'volatile uint'),model
def experiment(mode,name):
    seq={'arrays':arrays,'pressure':pressure}[name.split('-')[0]]
    result=[]
    for key,src,model in seq(name.endswith('small')):
        row=dispatch(mode,key,src,model)
        if mode=='run':print(*row[:-2],flush=True)
        result.append(row)
    save(n/(name+'.csv'),header,result,mode)
    print(name,len(result),'full CPU checks')
if __name__=='__main__':experiment(sys.argv[1],sys.argv[2])
