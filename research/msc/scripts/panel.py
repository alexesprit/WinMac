"""Pipeline-only panel using identical WinMac options and rooted signatures."""
from pathlib import Path
import os,sys,re,csv,subprocess as sp
from collections import defaultdict
root=Path(__file__).resolve().parents[2]
a=root/'msc/artifacts'
d=a/'panel'
d.mkdir(exist_ok=True)
data=Path.home()/'WinMac/reports/compiler-next/containers'
selected={
 'a5dcdb5ab74beaeb':'resolve','46539424133f9b74':'resolve','230256e20bfd61ab':'resolve',
 '9a6eb0b35e956927':'negative','87df99711607dd60':'negative',
 '55679a0547649d0b':'votes','17af15c4015cb4b6':'votes',
 '0a5d4f9047b3dce4':'mixed','c9da71da40af2e28':'mixed','71883e40620a567a':'mixed',
 '2561af9577c47289':'mixed'}
def emit():
    for h,kind in selected.items():
        for v in ('a','h','v','hv'):
            if v=='h' and kind=='votes' or v=='v' and kind=='resolve' or v=='hv' and kind in ('resolve','votes'):continue
            exe=a/('candidate-match' if 'h' in v else 'vote')/'target/debug/examples/vote_emit'
            file=d/f'{h}-{v}.dxil'
            if not file.exists():
                sp.run([exe,data/(h+'.cdxil'),file],env=dict(os.environ,STUDY_VOTES='2' if 'v' in v else '0'),check=True)
            print(h,v,file.stat().st_size,flush=True)
            if kind=='negative' and v!='a':assert (d/f'{h}-a.dxil').read_bytes()==file.read_bytes()
def run():
    files=sorted(d.glob('*.dxil'))
    needed=[f.stem for f in files if not f.with_suffix('.metallib').exists() and (selected[f.stem.split('-')[0]]!='negative' or f.stem.endswith('-a'))]
    if needed:sp.run([sys.executable,a.parent/'scripts/convert.py','--panel',*needed],check=True)
    w=csv.writer((root/'msc/raw/panel.csv').open('w',buffering=1))
    w.writerow('shader kind variant xyz dxil_B mtlb_B main_B tg_B dx_bar air_bar tg_signatures dx_fptrunc air_fptrunc'.split())
    for f in files:
        h,mode=f.stem.split('-')
        if selected[h]=='negative' and mode!='a':continue
        lib=f.with_suffix('.metallib')
        dx=Path(str(f)+'.dis').read_text()
        air=f.with_name(f.stem+'-typed.original.ll').read_text()
        shape=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
        simd,tg=sp.check_output([a/'archive-panel',*shape,lib],text=True).strip().split(',')
        assert int(simd)==32
        ar=Path(str(lib)+'.archive')
        sp.run([root/'agx/scripts/extract',ar],check=True,stdout=sp.DEVNULL)
        raw=Path(str(ar)+'.bin').read_bytes()
        w.writerow([h,selected[h],mode,'x'.join(shape),f.stat().st_size,lib.stat().st_size,len(raw),tg,dx.count('call void @dx.op.barrier'),air.count('call void @air.wg.barrier'),raw.count(bytes.fromhex('275100060000')),dx.count(' = fptrunc '),air.count(' = fptrunc ')])
if __name__=='__main__':(emit if sys.argv[1]=='emit' else run)()
