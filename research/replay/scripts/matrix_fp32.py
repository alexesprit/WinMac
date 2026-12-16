"""FP32 four-by-16 Gram witness. Compare fused and separate ordering and both Metal APIs."""
from matrix_device import *
from matrix_version import version
import ctypes
from array import array
def host_source():
    s=(src/'matrix_lane.m').read_text()
    s=s.replace('#include "archive.h"','#include "'+str(src/'archive.h')+'"')
    s=s[:s.index('    float *a=result.contents;')]
    a,b=s.index('    id<MTLBuffer> result'),s.index('    id<MTLCommandQueue>')
    s=s[:a]+'''    const size_t groups=48,n=groups*5*256;
    id<MTLBuffer> result=[gpu newBufferWithLength:4*n+128 options:MTLResourceStorageModeShared];
    memset(result.contents,0xfe,4*n+128);
    assert(fread(result.contents,4,n,stdin)==n && getc(stdin)==EOF);
'''+s[b:]
    s=once(s,'dispatchThreadgroups:MTLSizeMake(1,1,1)','dispatchThreadgroups:MTLSizeMake(groups,1,1)')
    return s+'''    for(size_t i=n;i<n+32;i++)assert(((uint32_t*)result.contents)[i]==0xfefefefe);
    assert(fwrite(result.contents,4,n,stdout)==n);
}}
'''
def frames():
    seed=1203
    for g in range(48):
        a=[]
        for i in range(256):
            seed=(seed*1664525+1013904223)&0xffffffff
            a.append((seed%7)-3. if g<8 else ((seed>>8)-8388608)/8388608.)
        if g>=40:
            a[0]=0.;a[16]=float('inf');a[32]=2.**-148;a[48]=-0.
        yield a
def execute_fp(task,tag):
    out,dest=version(task,tag,'26.2','matrix_fp32.metal')
    _,exe=host(task,tag+'Host',host_source())
    ir=(out/'shader.ll').read_text()
    assert 'llvm.fmuladd.f32'not in ir and '@air.fma.f32('in ir and ' fadd float 'in ir
    words=array('f')
    for a in frames():words.extend(a+[0.]*1024)
    assign(task,out/'x.bin',words.tobytes())
    if task=='run'and not (out/'y.bin').exists():
        held=view_combo.lock()
        res=sp.check_output([exe,out/'shader.metallib'],input=words.tobytes(),timeout=45)
        assign(task,out/'y.bin',res)
    output=array('f');output.frombytes((out/'y.bin').read_bytes())
    assert len(output)==len(words)
    fm=ctypes.CDLL(None).fmaf
    fm.argtypes=[ctypes.c_float]*3;fm.restype=ctypes.c_float
    def f(v):return ctypes.c_float(v).value
    def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
    def eq(a,b):return bits(a)==bits(b)or math.isnan(a)and math.isnan(b)
    result=[];stats=defaultdict(Counter)
    methods=['fma','separate','sg','mp']
    for group,a in enumerate(frames()):
        kind='integer' if group<8 else 'finite'if group<40 else 'gate'
        base=group*1280
        assert words[base:base+256].tobytes()==output[base:base+256].tobytes()
        for i in range(16):
            for j in range(i//4*4,i+1):
                offset=16*i+j
                x,y=a[i*16:i*16+16],a[j*16:j*16+16]
                z=0. if any((bits(v)&0x7f800000)==0 for v in (x[0],y[0]))else f(x[0]*y[0])
                separate=ordered=z
                for k in range(1,16):
                    separate=f(separate+f(x[k]*y[k]))
                    ordered=fm(x[k],y[k],ordered)
                samples=[output[base+offset+256*m]for m in range(1,5)]
                result.append([kind,group,i,j,*[f'{bits(u):08x}'for u in [ordered,separate,*samples]]])
                for path,x0 in zip(methods,samples):
                    stats[kind,path].update(n=1,fused=int(not eq(x0,ordered)),split=int(not eq(x0,separate)),
                        raw=int(bits(x0)!=bits(ordered)),special=int(not math.isfinite(x0)))
    save(dest/'values.csv','stimulus group i j cpu_fma cpu_split fma separate sg mpp',result,task)
    table=[]
    for key,v in stats.items():
        table.append([*key,*v.values()])
        print(*table[-1])
    save(dest/'results.csv','stimulus variant words diff_fused diff_split raw_fused nonfinite',table,task)
    save(dest/'hashes.csv','name sha',[[p.name,sha(p)]for p in sorted(out.glob('*'))if p.is_file()],task)
    for group in ('integer','finite','gate'):
        assert not stats[group,'fma']['fused'] and not stats[group,'separate']['split']
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);execute_fp(task,tag)
