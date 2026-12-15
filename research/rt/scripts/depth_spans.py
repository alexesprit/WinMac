"""Build a bounded list writer and verify every field, including overflow."""
from span_source import *
def capacity(plan):
    assert plan.startswith('span')
    return int(plan[4:].removesuffix('layers').rstrip('t'))
def source_for(h,route,kind,plan,phase):
    n=capacity(plan)
    if kind=='reg-voxel' and plan=='span6layers':
        from queue_promote import test
        return encode(h,route,'register6',test(h,route,'audit'),phase)
    if plan.endswith('layers'):
        from layer_build import options
        assert kind=='all' or kind in options
        kind='all';plan=plan.removesuffix('layers')
    if kind=='all':text=rewrite(Column(source(h,route)),route,n)
    else:raise ValueError(kind)
    return encode(h,route,plan.rstrip('t'),text,phase)
def make_host(plan):
    n=capacity(plan)
    s=driver()
    assert 'nbytes=116*32*48,' in s and 'U flags[4]={0,0,68,0};' in s
    s=s.replace('nbytes=116*32*48,',f'nbytes={16*stride*(1+2*n)},')
    s=s.replace('U flags[4]={0,0,68,0};','U flags[4]={86,3712,68,'+str(n)+'};')
    s=s.replace('usage:MTLResourceUsageWrite];','usage:MTLResourceUsageRead|MTLResourceUsageWrite];')
    assert 'useResource:lists[l] usage:MTLResourceUsageRead|MTLResourceUsageWrite' in s
    make_driver(s,plan+'_host')
    p=samples/(plan+'.metallib')
    shutil.copyfile(samples/'spans.metallib',p)
def check_spans(dest,k,table,vol,plan):
    n=capacity(plan);raw=(dest/(k+'.records')).read_bytes()
    assert len(raw)==stride*(1+2*n)*16
    pred=bytearray(len(raw));sent=vox=0
    for (x,y),events in table.items():
        i=y*86+x
        eligible=events if not k.endswith('-clear') else []
        head=[min(len(eligible),n),0,0,0]
        for j,(phase,lo,hi,cut) in enumerate(eligible):
            if j>=n:
                head[0]|=1<<31
                for z in range(lo,hi):head[1+(z>>5)]|=1<<(z&31)
                continue
            sent+=1;vox+=hi-lo
            off=16*(lo*86*43+i)
            for q,surface in enumerate(vol):
                value=surface[off:off+12]
                meta=(lo|(hi<<16)) if q==0 else (cut if phase else 0x7fffffff)
                at=16*(i+(1+2*j+q)*stride)
                pred[at:at+16]=value+struct.pack('<I',meta&0xffffffff)
                for z in range(lo,hi):
                    p=16*(z*86*43+i)
                    alpha=float(q==1 and z<=cut)
                    assert surface[p:p+16]==value+struct.pack('<f',alpha),(x,y,z,phase,lo,hi,cut)
        struct.pack_into('<4I',pred,16*i,*head)
    if raw!=pred:
        off=next(i for i,(x,y) in enumerate(zip(raw,pred)) if x!=y)
        raise AssertionError((k,off,raw[off:off+16].hex(),pred[off:off+16].hex()))
    return sent,vox,0
if __name__=='__main__':
    if sys.argv[1]=='metal':compile_msl(root/'rt/src/spans.metal','spans')
    for plan in sys.argv[2:]:
        for h in (g,other):
            for route in ('msc','direct'):print(source_for(h,route,'all',plan,sys.argv[1]).name,flush=True)
        if sys.argv[1]=='build':make_host(plan)
