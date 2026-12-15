"""Trace sign tags from unpacked RDNA through the tagged WinMac compiler, DXIL and MSC."""
from demand_build import *
import csv,hashlib
marker=root/'msc/artifacts/markers'
private=marker/'compiler'
results=root/'msc/raw'
fixture=Path.home()/'WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil'
marker.mkdir(exist_ok=True)
def prepare_markers():
    shutil.copytree(tree,private,dirs_exist_ok=True,ignore=shutil.ignore_patterns('target','synthetic'))
    emit=private/relative
    shutil.copyfile(root/'msc/src/markers.rs',emit/'markers.rs')
    shutil.copyfile(root/'msc/src/locate.rs',emit.parents[1]/'examples/locate.rs')
    p=emit/'mod.rs'
    edit(p,'fn prepare_for(container:', 'mod markers;\nfn prepare_for(container:')
    edit(p,'crate::range::build(&native.patched_code(), native.wave64, native.vgprs)?',
        'crate::range::build(&markers::mark(native.patched_code(),native.wave64), native.wave64, native.vgprs)?')
    sp.run(['cargo','build','--offline','-q','-p','winmac-shader','--example','matrix','--example','locate'],cwd=private,check=True)
    with (results/'marker-pcs.csv').open('w') as f:
        sp.run([private/'target/debug/examples/locate',fixture],stdout=f,check=True)
def keys(full=False):
    yield 'base',0
    yield 'all',(1<<64)-1
    subset=range(64) if full else [0,1,2,17,36,63]
    for k in subset:yield 's%02d'%k,1<<k
    for j in range(6):yield f'code{j}',sum(1<<i for i in range(64) if i&(1<<j))
    yield 'held',sum(1<<i for i in range(64) if ((i*1117+7)%257)%9 in (1,4,8))
def emit_tags(full):
    before=fixture.read_bytes()
    for name,mask in keys(full):
        dest=marker/(name+'.dxil')
        if not dest.exists():
            sp.run([private/'target/debug/examples/matrix',fixture,dest],env=dict(os.environ,
                STUDY_DEMAND='1',STUDY_FMA_MARKER=str(mask)),check=True)
        if not mask:assert dest.read_bytes()==(out/'demand.dxil').read_bytes()
        print(name,mask,dest.stat().st_size,flush=True)
    assert fixture.read_bytes()==before
def convert_tags(full):
    cmd=marker/'convert.py'
    body=(root/'msc/scripts/convert.py').read_text()
    body=body.replace('base=Path(__file__).resolve().parents[2]','base=Path('+repr(str(root))+')')
    body=body.replace("folder=base/'replay/artifacts'",'folder=Path('+repr(str(marker))+')')
    cmd.write_text(body)
    missing=[k for k,m in keys(full) if not (marker/(k+'-typed.original.ll')).exists()]
    if missing:sp.run([sys.executable,cmd,*missing],check=True)
def compile_tags(full):
    for name,mask in keys(full):
        lib=marker/(name+'.metallib')
        ar=Path(str(lib)+'.archive')
        if Path(str(ar)+'.bin').is_file():continue
        info=sp.check_output([root/'msc/artifacts/archive-panel','16','16','1',lib],text=True)
        assert info.strip()=='32,16384'
        sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
        print(name,flush=True)
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare_markers()
    for phase,fn in [('emit',emit_tags),('convert',convert_tags),('archive',compile_tags)]:
        if phase in sys.argv:fn('full' in sys.argv)
