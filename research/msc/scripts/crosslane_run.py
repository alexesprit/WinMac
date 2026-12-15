from crosslane import root,fixtures,d,os,sp,sys,csv,hashlib,struct
from waves_run import build,extract

def prepare():
    build()
    s=(d/'run.m').read_text()
    assert 'state.maxTotalThreadsPerThreadgroup >= 64' in s
    s=s.replace('>= 64','>= 32').replace('MTLSizeMake(64, 1, 1)','MTLSizeMake(32, 1, 1)')
    s=s.replace('uint64_t records[]={input.gpuAddress,0,input.length,output.gpuAddress,0,output.length};','''uint64_t records[]={output.gpuAddress,0,128};
            uint64_t root[]={input.gpuAddress,0,input.length};''')
    s=s.replace('[encoder setBytes:zero length:sizeof zero atIndex:2];','[encoder setBytes:root length:sizeof root atIndex:2];')
    (d/'cross.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',d/'cross.m','-o',d/'cross'],check=True)

def execute(inputs,label):
    with (root/'msc/raw'/(label+'.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('id label dxil_B main_B branch ballot first shuffle errors guards repeat hash'.split())
        for p in inputs:
            n=p.stem
            lib=d/(n+'.metallib');arc=d/(n+'.archive')
            expected=p.with_suffix('.expected').read_bytes()
            assert len(expected)==128
            source=p.with_suffix('.label').read_text()
            ll=(d/(n+'-typed.original.ll')).read_text()
            assert '!"air.max_work_group_size", i32 32' in ll
            def run(op):return sp.check_output([d/'cross',lib,'main','heap',arc,op],input=bytes(768))
            got=run('write')
            (d/(n+'.out')).write_bytes(got)
            same=got==run('load')
            assert len(got)==2048
            main=extract(arc)
            bad=[(i,f'{a:08x}',f'{b:08x}') for i,(a,b) in enumerate(zip(memoryview(got).cast('I'),memoryview(expected).cast('I'))) if a!=b]
            guards=sum(v!=0xcccccccc for v in memoryview(got[128:]).cast('I'))
            count=lambda op:sum('@air.simd_'+op in line and 'call ' in line for line in ll.splitlines())
            w.writerow([n,source,p.stat().st_size,len(main),ll.count('  br i1'),count('ballot'),count('broadcast_first'),count('shuffle'),len(bad),guards,same,hashlib.sha256(got).hexdigest()])
            print(n,len(bad),guards,same,bad[:3],flush=True)
if __name__=='__main__':
    prepare();execute(sorted(fixtures.glob('cross_*.dxil')),'crosslane')
