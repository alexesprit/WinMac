"""Optional APFS sharing for duplicate synthetic planes in two completed studies.

Retain the existing research-only safeguards, independent IDs, immutable
checksum list and post-clone verification. Never select a directory by path.
"""
from pathlib import Path
import inspect,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'rt/scripts'))
import plane_clones as pc
# Both series use only our synthetic Gather textures and the same plane names.
studies={'placement':('air','placement',9280),'gather':('msc','view/gather',2400)}
def only(text,old,new):
    assert text.count(old)==1
    return text.replace(old,new)
def adapt(name,action):
    base,area,n=studies[name]
    s=inspect.getsource(pc.main)
    s=only(s,"study in ('family','placement')","study == "+repr(area))
    s=only(s,"{'placement':9600,'family':7050}[study]",str(n))
    ctx=dict(vars(pc),base=root/base)
    d=ctx['base']/'artifacts'/area
    for p in d.rglob('gpu-*.bin'):
        local=p.relative_to(d)
        if name=='placement':
            assert len(local.parts)==3 and local.parts[0] in {'bridge','split','depth','grids'}
        else:
            assert len(local.parts)==2 and local.parts[0].startswith('grid-')
    exec(compile(s,'<fixed synthetic plane set>','exec'),ctx)
    ctx['main'](area,action)
if __name__=='__main__':adapt(*sys.argv[1:])
