"""Archive only the 14 changed pairs and record what reaches AIR."""
from inner_scan import *
def counts(f):
    dx=Path(str(f)+'.dis').read_text()
    ir=f.with_name(f.stem+'-typed.original.ll').read_text()
    assert re.search(r'NumThreads=\(32,\s*1,\s*1\)',dx)
    handles=[l for l in dx.splitlines() if 'call ' in l and '@dx.op.createHandleFromHeap' in l]
    def handle(sampler,per_lane):
        return sum(f'i1 {sampler}, i1 {per_lane})' in l for l in handles)
    def calls(s,name):return sum(name in l and 'call ' in l for l in s.splitlines())
    return [calls(dx,'@dx.op.waveReadLaneFirst'),handle('false','true'),handle('true','true'),
            calls(ir,'@air.simd_broadcast_first'),ir.count('  br i1 false,'),calls(ir,'@air.sample_texture_2d')]
def archive():
    table=[x for x in csv.DictReader((raw/'inner-scan.csv').open()) if int(x['changed'])]
    with (raw/'inner-panel.csv').open('w',buffering=1) as log:
        w=csv.writer(log)
        w.writerow('hash variant selected dxil_B mtlb_B main_B tg_B dx_first dx_nonuniform_image dx_nonuniform_sampler air_first air_false air_samples2d'.split())
        for row in table:
            h=row['hash']
            for variant in ['base','inner']:
                f=work/(h+'-'+variant+'.dxil')
                lib=f.with_suffix('.metallib')
                if variant=='base':
                    prev=a/'first-panel/programs'/lib.name
                    assert lib.read_bytes()==prev.read_bytes()
                    arc=Path(str(prev)+'.archive')
                    tg=next(x['tg_B'] for x in csv.DictReader((raw/'first-panel.csv').open()) if x['hash']==h and x['variant']=='base')
                else:
                    simd,tg=sp.check_output([a/'archive-panel','32','1','1',lib],text=True).strip().split(',')
                    assert simd=='32'
                    arc=Path(str(lib)+'.archive')
                    sp.run([root/'agx/scripts/extract',arc],stdout=sp.DEVNULL,check=True)
                body=Path(str(arc)+'.bin')
                w.writerow([h,variant,row['accepted'],f.stat().st_size,lib.stat().st_size,body.stat().st_size,tg,*counts(f)])
def summary():
    rows=list(csv.DictReader((raw/'inner-panel.csv').open()))
    assert len(rows)==28
    for k in list(rows[0])[3:]:
        values=[int(y[k])-int(x[k]) for x,y in zip(rows[::2],rows[1::2])]
        print(k,Counter(values) if len(set(values))<6 else [min(values),max(values)],sum(values))
if __name__=='__main__':
    if 'archive' in sys.argv:archive()
    summary()
