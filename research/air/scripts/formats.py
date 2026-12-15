"""Offline ablation on 16-bit float views. Keep all texture fences intact."""
from demand import *
root=Path(__file__).resolve().parents[2]
a=root/'replay/artifacts'
src=a/'stock-exact'
ll=src.with_suffix('.ll').read_text()
g=Graph(ll)
predicates=[];narrow=[]
for k,op in g.node.items():
    if op.startswith('icmp slt i32 '):
        address,=g.match(k,'icmp slt i32 $V, 0')
        assert g.node[address].startswith('load i32, i32 addrspace(1)*')
        predicates.append(k)
    if op.startswith('fptrunc float '):
        x,=g.match(k,'fptrunc float $V to half')
        if not g.node.get(x,'').startswith('select reassoc nsz arcp contract afn i1 '):continue
        test,elem,finite=g.match(x,'select reassoc nsz arcp contract afn i1 $V, float $V, float $V')
        word,=g.match(finite,'bitcast i32 $V to float')
        bits,=g.match(word,'and i32 $V, -8192')
        clamped,=g.match(bits,'bitcast float $V to i32')
        assert 'float @air.fast_clamp.f32(float '+elem+', float -6.550400e+04, float 6.550400e+04)' in g.node[clamped]
        vec,=g.match(elem,'extractelement <4 x float> $V, i64 [0123]')
        tup,=g.match(vec,r'extractvalue \{ <4 x float>, i8 \} $V, 0')
        assert '@air.read_texture_buffer_1d.v4f32' in g.node[tup]
        narrow.append((k,elem))
assert len(predicates)==16 and len(narrow)==48
for mode in ['clean','tags','half','combined']:
    lines=g.lines[:]
    if mode in ('tags','combined'):
        # All the fixture's stride words are 8. The sign test selects integer data.
        for k in predicates:lines[g.loc[k]]=f'  {k} = icmp slt i32 8, 0'
    if mode in ('half','combined'):
        # A Float16 texel widened to float already lies on the half grid.
        for k,elem in narrow:lines[g.loc[k]]=f'  {k} = fptrunc float {elem} to half'
    dst=str(a/('fmt-'+mode))
    text='\n'.join(lines)+'\n'
    Path(dst+'.input.ll').write_text(text)
    write(str(src),dst,'function(instcombine,simplifycfg,dce)',text)
    result=Path(dst+'.ll').read_text()
    assert result.count('call void @air.fence_texture_buffer_1d')==12
    print(mode,'clamps',result.count('call reassoc nsz arcp contract afn float @air.fast_clamp'),'tests',result.count('icmp slt i32'))
