"""Ablations enabled by the stronger 48-site address check.
The texture metadata assumptions apply only to known floating-point fixtures.
"""
from phase_lds import *
from phase_ir import inspect
def narrow(g):
    pred=[];half=[]
    for k,op in g.node.items():
        if op.startswith('icmp slt i32 '):
            ix,=g.match(k,'icmp slt i32 $V, 0')
            addr,=g.match(ix,r'load i32, i32 addrspace\(1\)\* $V, align 4')
            p,=g.match(addr,r'bitcast float addrspace\(1\)\* $V to i32 addrspace\(1\)\*')
            entry,i=g.match(p,r'getelementptr float, float addrspace\(1\)\* $V, i64 $V')
            assert g.node[entry]=='bitcast i8 addrspace(1)* %..unpack to float addrspace(1)*'
            assert g.node[i].startswith('zext i32 ')
            pred.append(k)
        if op.startswith('fptrunc float '):
            x,=g.match(k,'fptrunc float $V to half')
            choice='select reassoc nsz arcp contract afn i1 '
            if not g.node.get(x,'').startswith(choice):continue
            test,elem,finite=g.match(x,choice+'$V, float $V, float $V')
            word,=g.match(finite,'bitcast i32 $V to float')
            bits,=g.match(word,'and i32 $V, -8192')
            clamp,=g.match(bits,'bitcast float $V to i32')
            assert 'float @air.fast_clamp.f32(float '+elem+', float -6.550400e+04, float 6.550400e+04)' in g.node[clamp]
            vec,=g.match(elem,'extractelement <4 x float> $V, i64 [0123]')
            tup,=g.match(vec,r'extractvalue \{ <4 x float>, i8 \} $V, 0')
            assert '@air.read_texture_buffer_1d.v4f32' in g.node[tup]
            half.append((k,elem))
    return pred,half
def transform(s,h,mode,proved):
    g=Graph(s)
    pred,half=narrow(g)
    assert (len(pred),len(half))==((88,72) if h==1 else (16,48))
    lines=g.lines[:]
    if mode in ['notag','fmt','fmtbound','fmtbound2']:
        for k in pred:lines[g.loc[k]]=f'  {k} = icmp slt i32 0, 0'
    if mode in ['grid','fmt','fmtbound','fmtbound2']:
        for k,v in half:lines[g.loc[k]]=f'  {k} = fptrunc float {v} to half'
    if mode in ['bounds','fmtbound','fmtbound2']:
        for k in proved:
            assert re.fullmatch(r'icmp ult i32 %\d+, (4096|1024)',g.node[k])
            lines[g.loc[k]]=f'  {k} = icmp eq i32 0, 0'
    result='\n'.join(lines)+'\n'
    if mode=='fmtbound2':
        result,_,desc=select(result,2)
        assert desc
    return result
modes=['opt','bounds','notag','grid','fmt','fmtbound','fmtbound2']
def prepare():
    for h in [1,2]:
        base=text(h,'srv');names=inspect(h,base)
        s=ablate(base,'both')
        for k in modes:
            result=transform(s,h,k,names)
            stem=str(work/f'h{h}-{k}')
            Path(stem+'.input.ll').write_text(result)
            write(str(work/f'h{h}-srv'),stem,'function(instcombine,simplifycfg,dce)',result)
def tests(label):
    rev='rev' in label
    variants=['current','srv','both',*modes,'msl']
    qs=[(h,m,32,3 if h==1 else 32,0) for h in [1,2] for m in [53,115]]
    run(label,variants,qs[::-1] if rev else qs,11,48,modes=(0,5),split=True,reverse=rev,chains=(1,3))
    audit(label)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':prepare()
        elif arg in ['bounds','bounds-rev']:tests(arg)
        else:raise ValueError(arg)
