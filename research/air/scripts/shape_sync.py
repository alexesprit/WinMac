"""Matched ablation of texture fences in the 3 retained heap layouts.
Only admissible for this replay's disjoint, single-owner, in-bounds matrix slices.
"""
from passes import write
from pathlib import Path
import re,sys
from collections import Counter
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'replay/scripts'))
from shape_bench import work,diag,run,inputs
from shape_check import audit
v=r'%[-.\w]+'
addr=r'\(%struct\._texture_buffer_1d_t addrspace\(1\)\* ('+v+r')'
call=re.compile(r'^  (?:'+v+r' = )?call [^@\n]*@air\.(read|write|fence)_texture_buffer_1d(?:\.v4f32)?'+addr+r'[^\n]*?\)\n',re.M)
def text(h,k='tagged'):
    return next(p.read_text() for ex in ['.ll','-typed.original.ll'] if (p:=work/f'h{h}-{k}{ex}').exists())
def fence_edits(s,mode):
    tags=list(call.finditer(s))
    assert len(tags)==s.count('_texture_buffer_1d(')+s.count('_texture_buffer_1d.v4f32(')-3
    writers={m[2] for m in tags if m[1]=='write'}
    assert len(writers)==1
    inputs={m[2] for m in tags if m[1]=='read'}-writers
    assert len(inputs)==2
    target={'rf':inputs,'cf':writers,'af':inputs|writers,'id':set()}[mode]
    for i,m in enumerate(tags):
        if m[1]!='fence':continue
        n=tags[i+1]
        assert (n[1],n[2],n.start())==('read',m[2],m.end())
    return call.sub(lambda m:'' if m[1]=='fence' and m[2] in target else m[0],s)
def prepare():
    for h in range(3):
        source=text(h);modes=['id','rf','cf','af']
        for mode in modes:
            result=fence_edits(source,mode)
            n=result.count('call void @air.fence_texture_buffer_1d')
            print(h,mode,n)
            assert n==([72,16,56,0] if h==1 else [12,4,8,0])[modes.index(mode)]
            write(str(work/f'h{h}-tagged'),str(work/f'h{h}-{mode}'),'verify',result)
def test(label):
    reverse='rev' in label
    dims=diag()+[(0,50,128,32,0),(1,115,32,3,0),(2,115,32,32,0)]
    if reverse:dims.reverse()
    run(label,['current','tagged','id','rf','cf','af','msl'],dims,11,40,
        modes=(0,5),split=reverse,reverse=reverse,chains=(1,3))
    audit(label)
    for h in range(3):
        assert (work/f'h{h}-tagged.metallib.archive.bin').read_bytes()==(work/f'h{h}-id.metallib.archive.bin').read_bytes()
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':prepare()
        elif op in ['fence','fence-rev']:test(op)
        else:raise ValueError(op)
