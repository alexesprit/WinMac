"""Compile a *local* pre-DXIL graph into a small host interpreter stream.
Only admit the enumerated Gather shapes. Check every raw-address and read mask.
"""
from whole import *
from collections import Counter
ops='literal group tid buffer raw tex store sample gather compare first fma max min unary bits extract trunc bitcast zext tofp tosi toui select phi cmp gep load jump cond ret add sub mul lshr ashr shl and or xor fa fs fm fd'.split()
def make(p):
    vals=p.handles()
    for i in range(len(p.br)):assert 'b'+str(i) in p.br
    def operand(x):
        t=int(x[1:]);assert x[0] in 'cv' and t<(1000 if x[0]=='c' else 19000)
        return t+(19000 if x[0]=='c' else 0)
    def idx(k):
        src,x,kind,prop=vals[k]
        if src=='fixed':assert (x,kind,prop)==(255,11,0);return 999
        return x
    records=[];usage=Counter();raw=[];reads=[];stores=[]
    def add(op,key,*args):
        seq=[ops.index(op),operand(key),*args]
        assert len(seq)<=12
        records.append(struct.pack('<12I',*[x&0xffffffff for x in seq],*[0]*(12-len(seq))))
        usage[op]+=1
    gvalues=p.lit(p.d['g0'][-1]);assert len(gvalues)==70
    blocks=[];initial=[];phi=0
    for line in p.code.splitlines():
        k,*q=line.split()
        if k.startswith('c') and k[1:].isdigit():
            if q[1] in ['int','float']:initial.extend([operand(k),int(q[2])&(1 if q[0]=="i1" else 0xffffffff)])
        elif k=='block':
            assert int(q[0][1:])==len(blocks)
            blocks.append(len(records));phi=0
        elif k=='cond':add('cond',q[0],int(q[1][1:]),int(q[2][1:]))
        elif k=='br':add('jump','c0',int(q[0][1:]))
        elif k=='ret':add('ret','c0')
        elif k.startswith('v'):
            ty,kind,*args=q
            def emit(op,*more):add(op,k,*more)
            if kind=='call':
                name,opcode,*z=args
                name=name[6:].split('.')[0]
                if name in ('createHandleFromHeap','createHandleFromBinding','annotateHandle'):continue
                code=p.lit(opcode)
                if name=='groupId':assert p.lit(z[0])==0;emit('group')
                elif name=='threadIdInGroup':emit('tid',p.lit(z[0]))
                elif name=='cbufferLoadLegacy':
                    assert p.lit(z[1])==1 and vals[z[0]]==('fixed',0,13,32)
                    emit('literal',*base[4:])
                elif name=='rawBufferLoad':
                    h,offset,more,mask,align=z
                    assert vals[h][2:]==(11,0) and p.lit(more)==None and p.lit(align)==4
                    n=p.lit(mask);assert n in (1,3,7,15)
                    slot=idx(h);off=p.addr(offset);end=off+4*n.bit_length()
                    assert off>=0 and end<=32768 and off%4==0
                    if offset[0]=='v':assert slot==999 and off==4*273
                    raw.append([k,slot,off,end]);emit('raw',slot,operand(offset),n.bit_length())
                elif name=='bufferLoad':
                    assert idx(z[0])==273 and p.lit(z[2])==None
                    emit('buffer',operand(z[1]),int(ty.endswith('i32')))
                elif name=='textureLoad':
                    h,level,x,y,z0,*off=z
                    assert p.lit(level) in (None,0) and all(p.lit(t)==None for t in off)
                    slot=idx(h)
                    reads.append((k,slot,x,y,z0));emit('tex',slot,operand(x),operand(y),0 if p.d[z0][1]=='undef' else operand(z0))
                elif name=='textureStore':
                    h,x,y,z0,*data,mask=z
                    assert p.lit(mask)==15 and len(data)==4 and vals[h][2] in [4098,4100]
                    slot=idx(h)
                    stores.append((k,slot,x,y,z0))
                    emit('store',slot,operand(x),operand(y),0 if p.d[z0][1]=='undef' else operand(z0),*map(operand,data))
                elif name in ['sampleLevel','sampleCmpLevelZero','textureGather']:
                    h,s,x,y,layer,u,*tail=z;slot=idx(h)
                    assert vals[s][0]=='fixed' and vals[s][2] in (14,32782)
                    assert all(p.lit(t) in [0,None] for t in tail[:-1]) and p.lit(u)==None
                    if name=='textureGather':assert p.lit(tail[-1])==0
                    emit({'sampleLevel':'sample','sampleCmpLevelZero':'compare','textureGather':'gather'}[name],
                         slot,operand(x),operand(y),0 if p.d[layer][1]=='undef' else operand(layer),operand(tail[-1]))
                elif name=='waveReadLaneFirst':emit('first',operand(z[0]))
                elif name=='tertiary':assert code==46;emit('fma',*map(operand,z))
                elif name=='binary':emit({35:'max',36:'min'}[code],*map(operand,z))
                elif name=='unary':emit('unary',operand(z[0]),code)
                elif name=='unaryBits':emit('bits',operand(z[0]),code)
                else:raise ValueError((k,name))
            elif kind=='extract':emit('extract',operand(args[0]),int(args[1]))
            elif kind=='bin':
                op,x,y=args
                name={'Add':'fa','Sub':'fs','Mul':'fm','SDiv':'fd'}[op] if ty=='float' else op.lower()
                emit(name,operand(x),operand(y),64 if ty=='i64' else 32)
            elif kind=='cast':
                op,x=args
                emit({'SiToFp':'tofp','FpToUi':'toui','FpToSi':'tosi'}.get(op,op.lower()),operand(x))
            elif kind=='cmp':emit('cmp',operand(args[1]),operand(args[2]),int(args[0]))
            elif kind=='select':emit('select',*map(operand,args))
            elif kind=='phi':
                assert len(records)==blocks[-1]+phi;phi+=1
                emit('phi',len(args)//2,*[operand(t) if i%2==0 else int(t[1:]) for i,t in enumerate(args)])
            elif kind=='gep':
                assert args[:2]==['a70_i32','g0'] and p.lit(args[2])==0
                emit('gep',operand(args[3]))
            elif kind=='load':emit('load',operand(args[0]))
            else:raise ValueError(q)
        else:assert k in ['compute','g0']
    with (r/(p.h+'-memory.csv')).open('w') as f:
        w=csv.writer(f);w.writerow('reg slot offset end'.split());w.writerows(raw)
    with (r/(p.h+'-texture.csv')).open('w') as f:
        w=csv.writer(f);w.writerow('reg slot x y z use'.split())
        for typ,items in [('store',stores),('read',reads)]:
            for seq in items:w.writerow([*seq,typ])
    desc={i:kind for key,(typ,i,kind,prop) in vals.items() if typ=='heap'}
    assert len(desc)==52 and list(sorted(i for i,x in desc.items() if x>=4096))==list(range(281,291))
    with (a/(p.h+'.slots')).open('w') as f:
        for i in sorted(desc):print(i,desc[i],file=f)
    with (a/(p.h+'.ops')).open('wb') as f:
        arr=[len(blocks),len(records),len(initial),*blocks,*initial,*gvalues]
        f.write(struct.pack('<%dI'%len(arr),*[x&0xffffffff for x in arr]))
        for item in records:f.write(item)
    print(p.h,len(records),len(raw),max(x[-1] for x in raw),len(blocks),len(stores),len(reads))
def build():
    (a/'ops.h').write_text('enum OP { '+', '.join('OP_'+op for op in ops)+' };\n')
    for h in [g,other]:make(Program(h))
    assert (a/(g+'.slots')).read_bytes()==(a/(other+'.slots')).read_bytes()
if __name__=='__main__':build()
