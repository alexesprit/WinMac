"""Specialize the restricted host interpreter in isolation for seven layouts."""
from family_screen import *
import inspect
import whole_code
from types import ModuleType
fm=fa/'model';rm=fr/'model'
for p in fm,rm:p.mkdir(exist_ok=True)
def replace(source,before,after):
    assert source.count(before)==1,before
    return source.replace(before,after)
def encoder():
    # Change just the table limits, extended opcodes and logging. Never eval a
    # shader string. The source here is the tracked Python function.
    s=inspect.getsource(whole_code.make).replace('19000','23000')
    s=s.replace('12I','16I').replace('<=12','<=16').replace('12-len','16-len')
    s=s.replace('==70','<=96').replace("'a70_i32'","f'a{len(gvalues)}_i32'")
    s=s.replace('len(desc)==52','len(desc) in (50,52,53,55)')
    s=s.replace('*blocks,*initial,*gvalues','len(gvalues),*blocks,*initial,*gvalues')
    s=replace(s,"elif name=='waveReadLaneFirst':",'''elif name in ('flattenedThreadIdInGroup','waveGetLaneIndex'):
                assert not z
                emit('lane')
            elif name=='waveActiveBit':
                assert code==120 and p.lit(z[1])==1
                emit('reduceOr',operand(z[0]))
            elif name=='legacyF16ToF32':
                assert code==131 and len(z)==1
                emit('half',operand(z[0]))
            elif name=='waveReadLaneFirst':'''.replace('\n','\n    '))
    s=replace(s,"'SiToFp':'tofp'","'UiToFp':'utof','SiToFp':'tofp'")
    s=replace(s,"idx(z[0])==273","idx(z[0]) in (21,273)")
    s=replace(s,"int(ty.endswith('i32')))","int(ty.endswith('i32')),idx(z[0]))")
    i=s.index('off=p.addr(offset)');j=s.index('raw.append(',i)
    s=s[:i]+'''
                    try:off=p.addr(offset)
                    except ValueError:
                        assert slot==116
                        off=None
                    end=None if off is None else off+4*n.bit_length()
                    if off is not None:assert off>=0 and end<=32768 and off%4==0
                    if slot==999:assert off in (4*273,4*21)
                    '''.lstrip(' ')+s[j:]
    s=replace(s,"max(x[-1] for x in raw)","max(x[-1] or 0 for x in raw)")
    return s
def descriptors(p):
    bs=p.handles()
    by=defaultdict(set)
    for o,i,k,t in bs.values():
        if o=='heap':by[i].add((k,t))
    assert all(len(b)==1 or (i in (21,273) and b=={(10,1028),(10,1033)}) for i,b in by.items())
    samplers={i for o,i,k,t in bs.values() if o=='fixed' and k==32782}
    assert samplers in ({6},{7})
    assert all(i<8 for o,i,k,t in bs.values() if o=='fixed' and k in (14,32782))
    slots=[]
    for j,(k,q) in enumerate(stores(p)[1::2]):
        b=p.at[k];z=q[7];cond=p.br[b][1]
        ty,phi,lo,pre,inc,back=p.d[z]
        assert phi=='phi' and b!=pre and p.d[inc][2]=='Add' and z in p.d[inc]
        end,=set(p.d[cond][3:])-{inc}
        if j:
            assert p.lit(end)==68
            alpha=p.d[p.d[q[-2]][-1]]
            test=p.d[alpha[2]]
            assert test[:4]==['i1','cmp','38',z]
            end=test[4] # late limit is always 68, store the cutoff register instead
        assert all(x.startswith('v') for x in [k,lo,end])
        slots.extend(int(x[1:]) for x in (k,lo,end))
    return [next(iter(samplers)),int(21 in by),*slots]
def code(mode):
    program=encoder()
    src=fm/'encoder.py'
    if mode=='build':src.write_text(program)
    assert src.read_text()==program
    scope=ModuleType('isolated_encoder')
    scope.__dict__.update(vars(whole_code))
    scope.ops=whole_code.ops+' lane half reduceOr udiv urem utof'.split()
    scope.a=fm;scope.r=rm
    exec(compile(program,str(src),'exec'),scope.__dict__)
    names='enum OP { '+', '.join('OP_'+op for op in scope.ops)+' };\n'
    header=fm/'ops.h'
    if mode=='build':header.write_text(names)
    assert header.read_text()==names
    info=[]
    for h in family:
        p=Program(h)
        desc=descriptors(p)
        if mode=='build':scope.make(p)
        files=[fm/(h+'.ops'),fm/(h+'.slots'),rm/(h+'-memory.csv'),rm/(h+'-texture.csv'),direct/(h+'.ssa')]
        assert sum(not row['offset'] for row in read(files[2]))==32*desc[1]
        info.append([h,*desc,len(p.br),*[sha(f) for f in files]])
    store_table(rm/'shapes.csv','hash sampler extra store0 begin0 end0 store1 begin1 cutoff blocks ops layout memory texture ssa',info,mode)
if __name__=='__main__':code(sys.argv[1])
