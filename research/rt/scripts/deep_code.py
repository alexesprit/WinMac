"""Compile the intact 9a6e graph for host evaluation with runtime descriptor checks.
Same in-memory instruction stream as the gate, now on all blocks.
"""
from resolve_code import *
import inspect
import resolve_code
deep=dest/'deep';raw=out/'deep'
for folder in (deep,raw):folder.mkdir(exist_ok=True)
def compile_stream():
    p=Resolve(focus);base[6:]=[0,4]
    new=ops+['uitofp','udiv','bor','blocked','tex3','trace','issue']
    # Reuse the operand, phi, block, arithmetic, call and binary format code.
    src=inspect.getsource(resolve_code.make)
    src=src.replace('active=chosen(label)','active=True')
    start=src.index('    def idx(');end=src.index('    records=',start)
    src=src[:start]+'''    def idx(k):
        src,x,kind,prop,expr=vals[k]
        if src=='fixed':assert (x,kind,prop)==(255,11,0);x=999
        else:assert src=='heap'
        if x is not None:
            if kind==12:kind=11
            assert use.setdefault(x,kind)==kind
        return x if expr==None else operand(expr)|0x80000000
'''+src[end:]
    src=src.replace("emit('struct',slot,operand(offset),n,vals[h][3],p.lit(more))","emit('struct',slot,operand(offset),n,vals[h][3],operand(more))")
    start=src.index("                elif name=='textureLoad':")
    end=src.index("                elif name=='waveReadLaneFirst':",start)
    src=src[:start]+'''                elif name=='textureLoad':
                    h,level,x,y,z0,*off=z
                    assert p.lit(level)==0 and all(p.lit(t)==None for t in off)
                    emit('tex',idx(h),operand(x),operand(y),operand(z0),vals[h][2])
                elif name=='textureStore':
                    h,x,y,z0,*data,mask=z
                    assert p.lit(mask)==15 and len(data)==4 and vals[h][2]==4098 and p.lit(z0)==None
                    emit('store',idx(h),operand(x),operand(y),0,*map(operand,data))
                elif name=='bufferStore':emit('blocked',idx(z[0]))
                elif name in ['sampleLevel','sample','textureGather','sampleCmpLevelZero']:
                    h,s,x,y,layer,u,*tail=z
                    assert vals[s][0] in ('sampler','fixed') and vals[s][1]!=None
                    assert all(p.lit(t) in [0,None] for t in tail[:-1])
                    if name=='textureGather':assert p.lit(tail[-1])==0
                    op={'textureGather':'gather','sampleCmpLevelZero':'compare'}.get(name,'sample')
                    emit(op,idx(h),operand(x),operand(y),operand(layer),operand(tail[-1]),vals[h][2],
                         vals[s][1],int(vals[s][0]=='sampler'))
                elif name=='getDimensions':
                    assert vals[z[0]][2]==1 and p.lit(z[1])==0
                    emit('dim',idx(z[0]))
                elif name=='waveActiveBit':
                    assert p.lit(z[1])==1
                    emit('bor',operand(z[0]))
'''+src[end:]
    src=src.replace('    assert use[294]', '    assert use[294]')
    src=src.replace("                if name in ('createHandleFromHeap'", """                if name=='annotateHandle' and vals[k][0]=='heap':
                    emit('trace',idx(k),vals[k][2],vals[k][3])
                if name in ('createHandleFromHeap'""")
    (deep/'compile.py').write_text(src)
    frame=dict(vars(resolve_code),dest=deep,ops=new,base=base)
    exec(compile(src,str(deep/'compile.py'),'exec'),frame)
    frame['make'](p)
    (deep/'ops.h').write_text('enum OP { '+', '.join('OP_'+op for op in new)+' };\n')
    with (raw/'dynamic.csv').open('w') as f:
        w=csv.writer(f);w.writerow('name block origin slot kind prop expression'.split())
        for k,z in p.slots().items():w.writerow([k,p.at[k],*z])
if __name__=='__main__':compile_stream()
