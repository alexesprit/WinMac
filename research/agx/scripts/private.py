"""Probe a single constant slot in an otherwise dynamic private uint array."""
from meta import *
def access(k,store=False,count=128,typ='uint',dynamic=False):
    assert count>=64 and count<=1024 and (count&(count-1))==0 and 0<=k<count
    mask=count-1
    limit=(1<<{'uint':32,'ushort':16,'uchar':8}[typ])-1
    code=f'''thread {typ} slab[{count}];
    uint shift=x[i+640]&{mask}u;
    #pragma clang loop unroll(disable)
    for(uint j=0;j<{count}u;j++) slab[(j+shift)&{mask}u]={typ}(x[64*j+i]);'''
    index=f'((x[128+i]+{k}u)&{mask}u)' if dynamic else str(k)
    if store:
        code+=f'''
    slab[{index}]={typ}(x[333+i]);
    uint q=i+12345u;
    #pragma clang loop unroll(disable)
    for(uint j=0;j<{count}u;j++) q=(q^uint(slab[j]))*0x01000193u;
    out[8*i]=q;'''
    else:code+=f'\n    out[8*i]=uint(slab[{index}]);'
    def model(i):
        shift=val(i+640)&mask;idx=((val(128+i)+k)&mask) if dynamic else k
        def read(j):return val(64*((j-shift)&mask)+i)&limit
        if not store:return read(idx)
        q=i+12345
        for j in range(count):q=((q^((val(333+i)&limit) if j==idx else read(j)))*0x01000193)&0xffffffff
        return q
    return f'idx-{"w" if store else "r"}-{typ}-{count}-{"d" if dynamic else "k"}{k}',kernel(code),model
def sets(name):
    if name=='sample':
        for st in (False,True):
            for k in (0,1,2,4,8,16,31,32,63,64,65,127):
                yield access(k,st)
    if name=='powers':
        for st in (False,True):
            for k in (0,1,2,3,7,15,30,31,60,61,62,63,64,65,67,71,79,95,127,128,191,255,319,511,575,767,1023):
                yield access(k,st,1024)
    if name=='test':
        for st in (False,True):
            for k in (5,6,9,13,14,17,25,33,42,47,55,58,66,68,70,75,81,93,101,117,123,126):
                yield access(k,st)
            for k in (5,6,10,19,20,24,26,38,54,58,68,69,70,72,76,77,92,122,124,129,130,141,162,187,210,
                      257,265,359,503,510,512,518,592,723,782,837,938,987,999,1010,1021,1022):
                yield access(k,st,1024)
def probe(mode,name):
    data=[]
    for k,src,model in sets(name):
        r1=dispatch(mode,k,src,model)
        data.append(r1)
        if mode=='run':print(*r1[:-2],flush=True)
    assert data
    save(n/('idx-'+name+'.csv'),header,data,mode)
    print(len(data),'full checks')
if __name__=='__main__':probe(*sys.argv[1:])
