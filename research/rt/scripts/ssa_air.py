"""Use the existing two conversion routes on the revised live SSA artifacts."""
from ssa_masks import *
modes=['off','first','local','owned','compact']
def convert(names):
    # The PR58 build adapter accepts only its private directory. Repoint an
    # experiment-local copy and leave the upstream or shared utilities alone.
    tool=dest/'convert.py'
    txt=(root/'msc/scripts/convert.py').read_text()
    txt=txt.replace('base=Path(__file__).resolve().parents[2]','base=Path(__file__).resolve().parents[3]')
    txt=txt.replace("work=base/'msc/artifacts'","work=base/'rt/artifacts/ssa-mask'")
    tool.write_text(txt.replace("folder=base/'replay/artifacts'","folder=work"))
    sp.run([sys.executable,tool,*names],check=True)
def alternate(names):
    import rt_air
    rt_air.a=dest
    for n in names:
        rt_air.generate(n)
def check(h,mode_list):
    for k in mode_list:
        name=h+'-'+k
        dx=(dest/(name+'.dxil.dis')).read_text()
        ssa=(dest/(name+'.ssa')).read_text()
        for tag,suf in [('msc','-typed.original.ll'),('direct','-rt-final.ll')]:
            f=dest/(name+suf)
            text=f.read_text()
            v=[dx.count('call i32 @dx.op.waveActiveBit.i32'),dx.count('call i32 @dx.op.waveReadLaneFirst.i32')]
            assert v==[ssa.count('call dx.op.waveActiveBit.i32'),ssa.count('call dx.op.waveReadLaneFirst.i32')]
            q=[text.count('call i32 @air.simd_or.u.i32'),text.count('call i32 @air.simd_broadcast_first.u.i32')]
            lib=dest/(name+('' if tag=='msc' else '-rt')+'.metallib')
            old=file(h,'.metallib') if tag=='msc' else direct/(h+'-rt.metallib')
            if k=='off':assert sha(old)==sha(lib)
            print(name,tag,v,q,lib.stat().st_size,sha(lib)==sha(old))
if __name__=='__main__':
    h=identify(sys.argv[2])
    opts=sys.argv[3:] or modes
    names=[h+'-'+k for k in opts]
    if sys.argv[1]=='direct':alternate(names)
    elif sys.argv[1]=='msc':convert(names)
    else:check(h,opts)
