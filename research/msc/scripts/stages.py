from pathlib import Path
import subprocess as sp,sys,csv,re
root=Path(__file__).resolve().parents[2]
w=csv.writer(sys.stdout)
w.writerow('case DXIL_B air_B main_B roundtrip_equal cse_main_B relocations dx_bar air_bar dx_ballot air_ballot dx_first air_first dx_or air_or dx_sample air_sample air_loads'.split())
for p in sorted((root/'rt/artifacts').glob('*.dxil'))+[root/'replay/artifacts/current.dxil',root/'replay/artifacts/A-hair.dxil',root/'air/artifacts/uint-base.dxil']:
    b=str(p)[:-5] if p.stem!='uint-base' else str(p)
    d=Path(str(p)+'.dis').read_text()
    a=Path((b+'-typed.ll') if p.stem!='uint-base' else str(p.parent/'typed.ll')).read_text()
    def native(s):return Path(b+s+'.metallib.archive.bin')
    raw=native('').read_bytes()
    reloc=sp.check_output(['xcrun','otool','-rv',b+'.metallib.archive.obj'],text=True)
    Path(b+'.reloc').write_text(reloc)
    def calls(s,op):return len(re.findall(r' call [^\n]*?@'+op,s))
    ctrl=native('-typed') if p.stem!='uint-base' else p.parent/'typed.metallib.archive.bin'
    w.writerow([p.stem,p.stat().st_size,Path(b+'.metallib').stat().st_size,len(raw),raw==ctrl.read_bytes(),native('-cse').stat().st_size if native('-cse').exists() else '-',sum('True' in l for l in reloc.splitlines()),calls(d,'dx.op.barrier'),calls(a,'air.wg.barrier'),calls(d,'dx.op.waveActiveBallot'),calls(a,'air.simd_ballot'),calls(d,'dx.op.waveReadLaneFirst'),calls(a,'air.simd_broadcast_first'),calls(d,'dx.op.waveActiveBit'),calls(a,'air.simd_or'),calls(d,'dx.op.sample'),calls(a,'air.sample'),a.count(' = load ')])
