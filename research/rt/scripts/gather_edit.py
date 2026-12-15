"""Controlled substitution inside a retained block. The oeq form requires FTZ.
Negative controls intentionally misclassify subnormals or all zero inputs.
"""
from gather import *
def edits(src,mode):
    g=Graph(src,True)
    lines=src.splitlines()
    index={m[1]:i for i,s in enumerate(lines) if (m:=re.match(r'^  (%[\w.]+) = ',s))}
    changes=[]
    for x,e in g.s.items():
        m=re.fullmatch(r'and i32 (%[\w.]+), 2139095040',e)
        if not m:continue
        users=list(g.users[x])
        assert len(users)==1 and g.s[users[0]]=='icmp eq i32 '+x+', 0'
        left=m[1];dst=users[0]
        a,b=index[x],index[dst]
        if mode=='ftz':
            lines[a]=f'  {x} = bitcast i32 {left} to float'
            lines[b]=f'  {dst} = fcmp oeq float {x}, 0.000000e+00'
        elif mode=='shift':
            lines[a]=f'  {x} = shl i32 {left}, 1'
            lines[b]=f'  {dst} = icmp ult i32 {x}, 16777216'
        elif mode=='mag':
            lines[a]=f'  {x} = and i32 {left}, 2147483647'
        elif mode=='drop':
            lines[b]=f'  {dst} = icmp eq i32 1, 0'
        else:raise ValueError(mode)
        changes.append(x)
    assert len(changes)==47
    return '\n'.join(lines)+'\n'
def build_set():
    s=gpu()
    for mode in ['ftz','shift','mag','drop']:
        result=compile_ir(mode,edits(s,mode))
        assert result.count('call { <4 x float>, i8 } @air.sample_texture_3d')==5
if __name__=='__main__':build_set()
