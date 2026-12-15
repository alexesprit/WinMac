"""Build PR58's local converter with an explicit size list for these experiments."""
from pathlib import Path
import subprocess as sp,os,sys,tempfile
base=Path(__file__).resolve().parents[2]
work=base/'msc/artifacts'
folder=base/'replay/artifacts'
if sys.argv[1:2]==['--synthetic']:
    folder=base/'direct/artifacts/full'
    del sys.argv[1]
elif sys.argv[1:2]==['--demand-panel']:
    folder=work/'demand-panel'
    del sys.argv[1]
elif sys.argv[1:2]==['--inner-branch']:
    folder=work/'inner/guard'
    del sys.argv[1]
elif sys.argv[1:2]==['--inner']:
    folder=work/'inner/panel'
    del sys.argv[1]
elif sys.argv[1:2]==['--first-panel']:
    folder=work/'first-panel/programs'
    del sys.argv[1]
elif sys.argv[1:2]==['--waves']:
    folder=work/'waves'
    del sys.argv[1]
elif sys.argv[1:2]==['--panel']:
    folder=work/'panel'
    del sys.argv[1]
inputs=[(folder/f'{v}.dxil').resolve(strict=True) for v in sys.argv[1:]]
assert inputs and all(f.read_bytes()[:4]==b'DXBC' and f.parent==folder for f in inputs)
s=sp.check_output(['sed','-n',r'/^{$/,/ -o "\$work\/convert"$/p','tools/macos/matmul-convert.sh'],cwd=base.parent,text=True)
assert s.count('data.length!=66612')==1
s=s.replace('data.length!=66612',''.join(f'data.length!={v.stat().st_size} && ' for v in inputs)+'data.length!=66612')
(work/'compile.inc').write_text(s)
lib=Path.home()/'WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources'
env=dict(os.environ,root=str(base.parent),work=str(work),WINMAC_MSC_LIB=str(lib/'libmetalirconverter.dylib'),DXC_LIB=str(lib/'libdxcompiler.dylib'))
def run(*args,**kw):sp.run(args,check=True,env=env,cwd=base.parent,**kw)
run('bash','-eu',work/'compile.inc')
if not (work/'dump').exists():run('xcrun','clang++','-arch','x86_64','-std=c++17','-O2',Path.home()/'WinMac/reports/compiler-next/dump.cpp','-o',work/'dump')
run(work/'dump',*inputs)
for f in inputs:
    dest=f.with_suffix('.metallib')
    # The upstream converter refuses to overwrite. Reproduce into a
    # fresh path and refuse to replace a saved non-identical result.
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        output=Path(temp)/dest.name
        with f.open('rb') as data:run(work/'convert',output,stdin=data)
        if dest.exists():
            if output.read_bytes()!=dest.read_bytes():raise RuntimeError(f'archived conversion differs: {dest}')
        else:output.rename(dest)
    run(base/'air/scripts/py',base/'air/scripts/transform.py',dest,f.with_name(f.stem+'-typed'),'typed')
