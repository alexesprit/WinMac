"""Full float-domain narrowing followed by a widening. One dispatch per 8M inputs."""
from pathlib import Path
import subprocess as sp,os,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
import full_run
d=full_run.d
a=root/'msc/artifacts'
def build():
    full_run.build()
    s=(d/'run.m').read_text()
    s=s.replace('n=1<<20','n=1<<23').replace('@".archive"','@".scan.archive"')
    s=s[:s.index('    for(int i=0;i<n;i++)')]+s[s.index('    unsigned slot='):]
    s=s[:s.index('    if(!differential)')]+s[s.index('    uint32_t zero'):]
    dispatch=s[s.index('        memset(b,0xa5'):s.index('        unsigned errors=0;')].replace('r<16','r<1')
    s=s[:s.index('    puts("trial,')]+'''    puts("chunk,first,variant,errors,guard_errors,firstout,lastout,gpu_us");
    int c=getenv("NAN_ONLY")?2:512;
    for(unsigned t=0;t<c;t++){
        uint32_t base=c==2?((t<<31)|0x7f800000u):t*n;
        for(int j=0;j<n;j++){
            uint32_t bits=base+j;
            a[j]=bits;
            float f;memcpy(&f,&bits,4);
            reference[j]=(bits&0x7fffffff)>0x7f800000?0x7fc00000:u32((float)(_Float16)f);
        }
        for(int i=1;i<argc;i++) @autoreleasepool {
'''+dispatch+'''
            unsigned errors=0,guard=0;
            for(int l=0;l<n;l++){
                guard+=((uint32_t*)dummy.contents)[l]!=0x67676767;
                errors+=reference[l]!=b[l];
            }
            printf("%u,%08x,%d,%u,%u,%08x,%08x,%.2f\\n",t,base,i,errors,guard,b[0],b[n-1],(cb.GPUEndTime-cb.GPUStartTime)*1e6);
            fflush(stdout);
            if(errors||guard){
                for(int j=0,seen=0;j<n&&seen<8;j++)if(reference[j]!=b[j]){
                    fprintf(stderr,"%s input=%08x expected=%08x got=%08x\\n",argv[i],a[j],reference[j],b[j]);
                    seen++;
                }
                return 2;
            }
        }
    }
}}
'''
    f=a/'scan.m'
    f.write_text(s)
    sp.run(['xcrun','clang','-O3','-fobjc-arc','-framework','Metal','-framework','Foundation','-I',root/'direct/src',f,'-o',a/'scan'],check=True)
if __name__=='__main__':
    build()
    if '--run' in sys.argv:
        name='nan-scan' if 'NAN_ONLY' in os.environ else 'float-scan'
        with (root/f'msc/raw/{name}.csv').open('x') as out,(root/f'msc/raw/{name}.log').open('w') as err:
            sp.run([a/'scan',*[d/('round'+k+'.metallib') for k in ('','.demand','.bare')]],check=True,env=dict(os.environ,SLOT='5'),stdout=out,stderr=err)
