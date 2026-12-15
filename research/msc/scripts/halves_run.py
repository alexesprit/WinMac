"""Run the original console-wave reference vectors through Metal on the local device."""
from halves import fixtures,root,sp,d,sys
from waves_run import build,extract
import csv,hashlib
def prepare():
    build()
    s=(d/'run.m').read_text()
    s=s.replace('BOOL heap=!strcmp(argv[3],"heap");','unsigned threads=atoi(argv[3]); assert(threads>0 && threads<=1024);')
    s=s.replace('>= 64','>= threads').replace('MTLSizeMake(64, 1, 1)','MTLSizeMake(threads, 1, 1)')
    s=s.replace('64*8*sizeof(uint32_t)','(threads+1)*8*sizeof(uint32_t)')
    s=s[:s.index('        if(heap){')]+'''
        uint64_t records[]={0,0,0,input.gpuAddress,0,input.length,output.gpuAddress,0,threads*32};
        uint64_t zero[4]={0},root[]={input.gpuAddress,0,input.length};
        [encoder setBytes:records length:sizeof records atIndex:0];
        [encoder setBytes:zero length:sizeof zero atIndex:1];
        [encoder setBytes:root length:sizeof root atIndex:2];
        [encoder useResource:input usage:MTLResourceUsageRead];
        [encoder useResource:output usage:MTLResourceUsageWrite];
''' +s[s.index('        [encoder dispatchThreadgroups:'):]
    s=s.replace("memset(output.contents, 0xcc, output.length);", """memset(output.contents, 0xcc, output.length);
        if(getenv("HALVES_INIT_ZERO")) memset(output.contents, 0, threads*32);""")
    s=s.replace('        fwrite(output.',  '        fprintf(stderr,"%lu\\n",(unsigned long)state.staticThreadgroupMemoryLength);\n        fwrite(output.')
    (d/'halves.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',d/'halves.m','-o',d/'halves'],check=True)

def execute(inputs,label,zero=False):
    import os
    env=dict(os.environ);env.pop('HALVES_INIT_ZERO',None)
    if zero:env['HALVES_INIT_ZERO']='1'
    with (root/'msc/raw'/(label+'.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('id label threads per_lane wave64 lds_bytes narrow dxil_B main_B tg_B barriers ballots first shuffles errors guards repeat hash'.split())
        for p in inputs:
            n=p.stem
            suffix='.zero' if zero else ''
            lib=d/(n+'.metallib');arc=d/(n+suffix+'.archive')
            expected=p.with_suffix('.expected').read_bytes()
            tag,group,per,w64,lds,narrow=p.with_suffix('.label').read_text().split()
            t,m=int(group),int(per)
            assert len(expected)==t*m*4
            ll=(d/(n+'-typed.original.ll')).read_text()
            assert f'!"air.max_work_group_size", i32 {t}' in ll
            def run(op):
                return sp.run([d/'halves',lib,'main',group,arc,op],env=env,input=bytes(768),stdout=sp.PIPE,stderr=sp.PIPE)
            first=run('write')
            if first.returncode:
                print(n,first.returncode,first.stderr.decode()[:500]); first.check_returncode()
            got=first.stdout
            (d/(n+suffix+'.out')).write_bytes(got)
            reload=run('load');reload.check_returncode()
            same=got==reload.stdout
            assert len(got)==(t+1)*32
            main=extract(arc)
            values=memoryview(got).cast('I')
            bad=[(i//m,i%m,hex(values[i//m*8+i%m]),hex(b)) for i,b in enumerate(memoryview(expected).cast('I')) if values[i//m*8+i%m]!=b]
            guards=sum(v!=0xcccccccc for i,v in enumerate(values) if i%8>=m or i>=t*8)
            count=lambda op:sum('@air.'+op in line and 'call ' in line for line in ll.splitlines())
            w.writerow([n,tag,t,m,w64,lds,narrow,p.stat().st_size,len(main),int(first.stderr.splitlines()[-1]),count('wg.barrier'),count('simd_ballot'),count('simd_broadcast_first'),count('simd_shuffle'),len(bad),guards,same,hashlib.sha256(got).hexdigest()])
            print(n,len(bad),guards,same,bad[:3],flush=True)
if __name__=='__main__':
    prepare()
    if 'zero' not in sys.argv:execute(sorted(fixtures.glob('halves_*.dxil')),'halves')
    execute([fixtures/'halves_062.dxil'],'halves-zero',True)
