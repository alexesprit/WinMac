"""Use the mask runner's original heap ABI. Keep data in its shared read-only table."""
from slice_memory import *
import mask_run,json
programs=['union','broadcast','lane','skip','clear','both','wrong']
def build(label,n,trials,table='',extra=''):
    assert n%64==0 and 0<n<=32768 and 0<trials<=24
    src=(a/'compare-masks.m').read_text()
    def swap(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    swap('N = 32768, B = 3',f'N = {n}, B = 1')
    swap('r <= 12',f'r <= {trials}')
    # Storage regions [0,131072), [131072,139264), [139264,143360).
    swap('t.gpuAddress,0,t.length,out.gpuAddress,0,N*16','''t.gpuAddress,0,131072,out.gpuAddress,0,N*16,
                    t.gpuAddress+131072,0,8192,t.gpuAddress+139264,0,4096''')
    swap('    void *ref=malloc',table+'\n    void *ref=malloc')
    swap('c < 9','c < 12')
    swap('hash32(x+1))}[c];','''hash32(x+1)),
                         0u,~0u,((i%8)==((i/256)%8))?(1u<<((i/2048)%32)):0u}[c];
'''+extra)
    path=slice_dir/(label+'.m')
    path.write_text(src)
    mask_run.runner=slice_dir/label
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',path,'-o',mask_run.runner],check=True)
def run(label,reverse,n,trials,table='',extra='',modes=programs):
    assert not (r/label).exists()
    build(label,n,trials,table,extra)
    paths=[str(slice_dir/(k+'.metallib')) for k in modes]
    mask_run.run(label,paths[::-1] if reverse else paths)
    with (r/label/'hashes.csv').open('w') as f:
        w=csv.writer(f);w.writerow('mode metallib archive native'.split())
        for mode in modes:
            lib=slice_dir/(mode+'.metallib')
            ar=r/label/(lib.name+'.archive')
            w.writerow([mode,sha(lib),sha(ar),sha(Path(str(ar)+'.bin'))])
if __name__=='__main__':
    if 'probe' in sys.argv:run(sys.argv[1],False,512,1)
    else:run(sys.argv[1],'reverse' in sys.argv,8192,12)
