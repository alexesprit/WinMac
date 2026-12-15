"""Single-program causal edits on both versions of AIR, after full graph generation."""
from water_cases import *
import ssa_air as ssa
import resolve_observe as ir
routes=('msc','direct')
kinds=('round','width','mip','pair','combined','wrong')
def original(route,local):
    return ssa.dest/(focus+('-local' if local else '-off')+('-rt' if route=='direct' else ''))
def library(route,kind):
    if kind in ('stock','local'):return original(route,kind=='local').with_suffix('.metallib')
    assert kind in kinds
    return b/(route+'-'+kind+'.metallib')
def make(route,kind):
    local=kind=='combined'
    source=original(route,local)
    file=Path(str(source)+('-final.ll' if route=='direct' else '-typed.original.ll'))
    text=file.read_text()
    first,second,arg=((88230,88269,88227) if route=='direct' else ((59901,59925,59897) if local else (59904,59928,59900)))
    prefix='%v' if route=='direct' else '%'
    def val(i):return prefix+str(i)
    op='call i32 @air.simd_broadcast_first.u.i32'
    assert text.count(op)==17-int(local)
    for ins in [first,second]:
        line=f'{val(ins)} = {op}(i32 {val(arg)})'
        assert text.count(line)==1
        condition=f'{val(ins+1)} = icmp eq i32 {val(ins)}, {val(arg)}'
        assert text.count(condition)==1
        at=text.index(line)
        query=text[at:text.index('\n  br ',at)]
        assert '@air.get_num_mip_levels_texture_2d' in query and '@air.is_null_texture_2d' in query
        if kind in ['pair','combined'] or kind==('width' if ins==first else 'mip'):
            text=subst(text,line,f'{val(ins)} = or i32 {val(arg)}, 0')
        if kind=='wrong' and ins==first:
            # Negative control: exits on the first value for every lane.
            # Only u32 with minimum width on lane zero (all reads in bounds).
            text=subst(text,condition,f'{val(ins+1)} = icmp eq i32 {val(ins)}, {val(ins)}')
    path=library(route,kind)
    ir.emit(route,text,path)
    print(route,kind,path.stat().st_size,text.count(op),sha(path)==sha(library(route,'stock')),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or kinds:
        for s in routes:make(s,k)
