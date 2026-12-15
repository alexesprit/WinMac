"""Reuse the WinMac MSC timing runner, with per-group input and CPU model."""
from halves import *
import csv,statistics,hashlib
names=['self','pair','odd','chain','force','diamond','exec','scc']
def build():
    s='#include "lock_oracle.h"\n'+(root/'msc/src/run.m').read_text()
    s=s[:s.index('    const int n=')]+'''
    const int n=2048*64;
    NSString *dest=@(getenv("DEST"));
    id<MTLBuffer> x=[d newBufferWithLength:n*4 options:0], y=[d newBufferWithLength:(n+64)*4 options:0];
    id<MTLBuffer> root=[d newBufferWithLength:256 options:0],dummy=[d newBufferWithLength:256 options:0];
    uint32_t *a=x.contents,*b=y.contents;
    uint32_t *expected=malloc(n*4);
    inputs_and_model(getenv("PROGRAM"),atoi(getenv("SITES")),n,a,expected);
    check([[NSData dataWithBytes:a length:n*4] writeToFile:[dest stringByAppendingPathComponent:@"input.bin"] atomically:YES],nil,"save input");
    check([[NSData dataWithBytes:expected length:n*4] writeToFile:[dest stringByAppendingPathComponent:@"expected.bin"] atomically:YES],nil,"save expected");
    memset(root.contents,0,256); memset(dummy.contents,0xd9,256);
    uint64_t heap[]={dummy.gpuAddress,0,256,x.gpuAddress,0,n*4,y.gpuAddress,0,n*4};
    uint64_t cbv[]={root.gpuAddress,0,256};
''' +s[s.index('    uint32_t zero'):]
    s=s.replace('t<14','t<18').replace('memset(b,0xa5,n*4);','memset(b,0xa5,(n+64)*4);')
    s=s[:s.index('        uint64_t pair')]+'''        [e setBytes:heap length:sizeof heap atIndex:0];
        [e setBytes:zero length:sizeof zero atIndex:1];
        [e setBytes:cbv length:sizeof cbv atIndex:2];
        [e useResource:dummy usage:MTLResourceUsageRead];
        [e useResource:root usage:MTLResourceUsageRead];
        [e useResource:x usage:MTLResourceUsageRead]; [e useResource:y usage:MTLResourceUsageWrite];
        [e dispatchThreadgroups:MTLSizeMake(n/64,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
''' +s[s.index('        [e endEncoding]'):]
    s=s[:s.index('        BOOL scale=')]+'''        if(!t){
            NSString *f=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"%d.out",i]];
            check([[NSData dataWithBytes:b length:(n+64)*4] writeToFile:f atomically:YES],nil,"save output");
        }
        for(int j=0;j<n;j++){
            if(b[j]!=expected[j]){
                if(!t && errors<5)fprintf(stderr,"%s id=%d got %08x expected %08x\\n",argv[i],j,b[j],expected[j]);
                errors++;
            }
        }
        for(int j=0;j<64;j++)check(b[n+j]==0xa5a5a5a5 && ((uint32_t *)dummy.contents)[j]==0xd9d9d9d9,nil,"guard");
''' +s[s.index('        printf("%d,%s,%.5f'):]
    s=s.replace('1e6/16','1e6').replace('        if(errors && !rounding)return 2;','')
    (d/'lockbench.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal','-I',root/'msc/src',d/'lockbench.m','-o',d/'lockbench'],check=True)
def execute(label,programs,variants):
    out=root/'msc/raw'/label;out.mkdir()
    for name in programs:
        case=out/name;case.mkdir()
        bases=[f'large_{name}_{v}' for v in variants]
        libs=[d/(n+'.metallib') for n in bases]
        kind,sites,form,*_=(fixtures/f'large_{name}_v0.label').read_text().split()
        assert kind==name and form=='form=lockstep'
        env=dict(os.environ,PROGRAM=name,SITES=sites,DEST=str(case));env.pop('ROUND_TEST',None)
        (case/'libraries.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in libs},indent=1))
        with (case/'samples.csv').open('w') as f,(case/'run.log').open('w') as log:
            sp.run([d/'lockbench',*libs],env=env,stdout=f,stderr=log,check=True)
        with (case/'extract.log').open('w') as log:
            sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
        samples=list(csv.DictReader((case/'samples.csv').open()))
        for lib in libs:
            data=[r for r in samples if r['path']==str(lib)]
            print(name,lib.stem,max(int(r['errors']) for r in data),round(statistics.median(float(r['us']) for r in data[2:]),2),flush=True)
if __name__=='__main__':
    build()
    execute(sys.argv[1],sys.argv[2:] or names,['v0','v2','v3'])
