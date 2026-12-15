"""Use a host implementation for every intrinsic and a distinct per-bit traversal."""
from slice_build import *
import statistics,math,struct
from slice_check import data,names
def function():
    text=check()
    ir='''define void @one(i32 %slice53215, i32 %slice53253, float %slice50427, float %slice50430,
  float %slice50524, float %slice53085, i32* %state, i8* %res_heap.80.unpack,
  i8* %res_heap.81.unpack, i8* %res_heap.25.unpack) {
entry:
  %slice53257 = icmp eq i32 0, 0
'''
    for i in range(3):
        ir+=f'''  %a{i} = getelementptr i32, i32* %state, i32 {i}
  %slice{53246+i} = load i32, i32* %a{i}, align 4
'''
    ir+='  br label %slice53258\n'
    inner=rename(text[text.index('\n53258:'):text.index('\n55530:')])
    ir+=inner.replace(' addrspace(1)','').replace(' reassoc nsz arcp contract afn','')
    ir+='\nslice55530:\n'
    for i,v in enumerate([55529,55524,55519]):
        ir+=f'  store i32 %slice{v}, i32* %a{i}, align 4\n'
    ir+='  ret void\n}\n'
    maps={'air.fast_fmax.f32':'fmax','air.fast_fabs.f32':'fabs','air.fma.f32':'fma',
        'air.fast_rsqrt.f32':'rsqrt','air.fast_sqrt.f32':'sqrt','air.fast_saturate.f32':'sat',
        'air.convert.f.f32.f.f16':'ext'}
    for k,v in maps.items():
        declare,=[s for s in text.splitlines() if s.startswith('declare ') and '@'+k+'(' in s]
        assert k in ir
        ir+=declare.split(' local_unnamed_addr')[0]+'\n'
        ir=ir.replace('@'+k+'(','@host_'+v+'(')
    assert '@air.' not in ir and 'addrspace' not in ir
    blocks=['54257','53960','54331','54495','54497','53749']
    # Count entries after any phis. CPU only. Numbers identify labels in the private input.
    lines=ir.splitlines()
    for i,b in enumerate(blocks):
        pos,=[j for j,line in enumerate(lines) if line.startswith('slice'+b+':')]
        pos+=1
        while ' = phi ' in lines[pos]:pos+=1
        lines.insert(pos,'  call void @hit(i32 '+str(i)+')')
    return '\n'.join(lines)+'\ndeclare void @hit(i32)\n'
def build():
    path=slice_dir/'one.ll'
    path.write_text(function())
    sp.run(['xcrun','clang++','-std=c++17','-O2','-ffp-contract=off',root/'rt/src/slice_cpu.cpp',path,'-o',slice_dir/'cpu'],check=True)
def compare_cpu(folder):
    j=names(folder).index('union')
    with (folder/'cpu.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case words exact nonfinite above_1em4 above_1em3 p99 max_error max_abs'.split())
        for c in range(12):
            gpu=data(folder/f'output-{c}-{j}.bin')
            host=memoryview((folder/f'cpu-{c}.bin').read_bytes()).cast('I')
            assert len(gpu)==len(host) and gpu[3::4]==host[3::4]
            same=sum(x==y for i,(x,y) in enumerate(zip(gpu,host)) if i%4!=3)
            rel=[];absolute=[];nonfinite=0
            for i,(x,y) in enumerate(zip(gpu.cast('B').cast('f'),host.cast('B').cast('f'))):
                if i%4==3:continue
                if not math.isfinite(x) or not math.isfinite(y):
                    nonfinite+=1
                    continue
                d=abs(x-y)
                absolute.append(d);rel.append(d/max(1.,abs(y)))
            rel.sort()
            w.writerow([c,3*len(gpu)//4,same,nonfinite,sum(e>1e-4 for e in rel),sum(e>1e-3 for e in rel),rel[int(.99*len(rel))],max(rel),max(absolute)])
def host(folder):
    with (folder/'cpu-calls.csv').open('w') as f:
        f.write('case,lanes,calls,path0,path1,path2,path3,subpath3,nested\n');f.flush()
        sp.run([slice_dir/'cpu',folder],stdout=f,check=True)
    compare_cpu(folder)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:host(r/arg)
