"""Specialize the checked Gather host walk to a whitelist of Resolve blocks.
Never synthesize replacements for device entry points. CPU-only bytecode.
"""
from resolve_info import *
import whole_code
focus=identify('9a6e')
ops=whole_code.ops+'trap rem ballot lane at dim index half first32 struct'.split()
def chosen(b):
    return int(b[1:])<78 or b in ['b1362','b1371','b1372']
def make(p):
    assert p.h==focus
    b=base[:];b[6:]=[0,4]
    vals=p.slots()
    def operand(x):
        t=int(x[1:]);assert x[0] in 'cv' and t<(4096 if x[0]=='c' else 100000)
        return t+(100000 if x[0]=='c' else 0)
    use={}
    def idx(k):
        src,x,kind,prop,expression=vals[k]
        if src=='fixed':assert (x,kind,prop)==(255,11,0);x=999
        else:assert src=='heap' and x is not None
        assert use.setdefault(x,kind)==kind
        return x
    records=[];usage=Counter()
    def add(op,key,*args):
        seq=[ops.index(op),operand(key),*args]
        assert len(seq)<=20
        records.append(struct.pack('<20I',*[x&0xffffffff for x in seq],*[0]*(20-len(seq))))
        usage[op]+=1
    blocks=[];initial=[];phi=0;active=False
    for line in p.code.splitlines():
        k,*q=line.split()
        if k.startswith('c') and k[1:].isdigit():
            if q[1] in ['int','float']:initial.extend([operand(k),int(q[2])&(1 if q[0]=='i1' else 0xffffffff)])
        elif k=='block':
            label=q[0];assert int(label[1:])==len(blocks)
            blocks.append(len(records));phi=0;active=chosen(label)
            if not active:add('trap','c0')
        elif not active:continue
        elif k=='cond':add('cond',q[0],int(q[1][1:]),int(q[2][1:]))
        elif k=='br':add('jump','c0',int(q[0][1:]))
        elif k=='ret':add('ret','c0')
        elif k.startswith('v'):
            ty,kind,*args=q
            def emit(op,*more):add(op,k,*more)
            if kind=='call':
                name,opcode,*z=args;name=name.split('.')[2]
                if name in ('createHandleFromHeap','createHandleFromBinding','annotateHandle'):continue
                code=p.lit(opcode)
                if name=='groupId':emit('group',p.lit(z[0]))
                elif name in ('flattenedThreadIdInGroup','waveGetLaneIndex'):emit('lane')
                elif name=='cbufferLoadLegacy':
                    assert p.lit(z[1])==1 and vals[z[0]][:4]==('fixed',0,13,32)
                    emit('literal',*b[4:])
                elif name=='rawBufferLoad':
                    h,offset,more,mask,align=z
                    assert p.lit(align)==4 and p.lit(mask) in (1,3,7,15)
                    slot=idx(h);n=p.lit(mask).bit_length()
                    if vals[h][2]==12:
                        emit('struct',slot,operand(offset),n,vals[h][3],p.lit(more))
                    else:
                        assert vals[h][2:4]==(11,0) and p.lit(more)==None
                        emit('raw',slot,operand(offset),n)
                elif name=='bufferLoad':
                    assert vals[z[0]][2:4] in [(10,1028),(10,1033)] and p.lit(z[2])==None
                    emit('buffer',idx(z[0]),operand(z[1]),int(ty.endswith('i32')))
                elif name=='textureLoad':
                    h,level,x,y,z0,*off=z
                    assert vals[h][2:4]==(2,1033) and p.lit(level)==0 and all(p.lit(t)==None for t in [z0]+off)
                    emit('tex',idx(h),operand(x),operand(y),0)
                elif name=='textureStore':
                    h,x,y,z0,*data,mask=z
                    assert p.lit(mask)==15 and len(data)==4 and vals[h][2]==4098 and p.lit(z0)==None
                    emit('store',idx(h),operand(x),operand(y),0,*map(operand,data))
                elif name=='waveReadLaneFirst':emit('first32',operand(z[0]))
                elif name=='waveActiveBallot':emit('ballot',operand(z[0]))
                elif name=='waveReadLaneAt':emit('at',*map(operand,z))
                elif name=='legacyF16ToF32':emit('half',operand(z[0]))
                elif name=='tertiary':assert code==46;emit('fma',*map(operand,z))
                elif name=='binary':emit({35:'max',36:'min'}[code],*map(operand,z))
                elif name=='unary':emit('unary',operand(z[0]),code)
                elif name=='unaryBits':emit('bits',operand(z[0]),code)
                else:raise ValueError((k,name))
            elif kind=='extract':emit('extract',operand(args[0]),int(args[1]))
            elif kind=='bin':
                op,x,y=args
                name={'Add':'fa','Sub':'fs','Mul':'fm','SDiv':'fd'}[op] if ty=='float' else 'rem' if op=='URem' else op.lower()
                emit(name,operand(x),operand(y),64 if ty=='i64' else 32)
            elif kind=='cast':
                op,x=args
                emit({'SiToFp':'tofp','FpToUi':'toui','FpToSi':'tosi'}.get(op,op.lower()),operand(x))
            elif kind=='cmp':emit('cmp',operand(args[1]),operand(args[2]),int(args[0]))
            elif kind=='select':emit('select',*map(operand,args))
            elif kind=='phi':
                assert len(records)==blocks[-1]+phi;phi+=1
                emit('phi',len(args)//2,*[operand(t) if i%2==0 else int(t[1:]) for i,t in enumerate(args)])
            else:raise ValueError(q)
        else:raise ValueError((k,q))
    assert use[294]==4098
    with (dest/(p.h+'.slots')).open('w') as f:
        for i in sorted(use):print(i,use[i],file=f)
    with (dest/(p.h+'.ops')).open('wb') as f:
        arr=[len(blocks),len(records),len(initial),*blocks,*initial,*([0]*70)]
        f.write(struct.pack('<%dI'%len(arr),*[x&0xffffffff for x in arr]))
        for item in records:f.write(item)
    print(p.h,len(records),len(blocks),usage)
if __name__=='__main__':
    (dest/'ops.h').write_text('enum OP { '+', '.join('OP_'+op for op in ops)+' };\n')
    make(Resolve(focus))
