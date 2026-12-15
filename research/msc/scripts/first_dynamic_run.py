"""Compute physical wave oracles from the actual input buffer and check all 4 words."""
from first_dynamic import *
def harness():
    full_run.build()
    s=(full_run.d/'run.m').read_text()
    s=s[:s.index('    BOOL composition=')]+'''    BOOL differential=NO;
    BOOL nested=!strcmp(name,"nested"), reveal=strstr(name,"Exec")!=NULL;
'''+s[s.index('    unsigned slot='):]
    s=s[:s.index('    if(!differential)')]+'''    unsigned active=0, waves=0, first_not_zero=0;
    for(unsigned base=0;base<n;base+=128){
        unsigned wave=base/128,mask=0;
        for(unsigned lane=0;lane<32;lane++){
            unsigned pos=base+lane*4;
            uint32_t test=a[pos]>>30;
            if(wave<32)test=lane==wave?3:0;
            if(wave==32)test=0;
            if(wave==33)test=3;
            if(wave==34)test=lane&1?3:0;
            a[pos]=test;
            if(nested ? test==3 : (test&1))mask|=1u<<lane;
        }
        unsigned chosen=mask?__builtin_ctz(mask):0;
        uint32_t source=a[base+4*chosen+1];
        waves+=mask!=0;
        first_not_zero+=chosen>0;
        for(unsigned lane=0;lane<32;lane++){
            unsigned pos=base+lane*4;
            BOOL live=(mask>>lane)&1;
            active+=live;
            reference[pos]=live?source:0;
            reference[pos+1]=(live&&reveal)?mask:0;
            reference[pos+2]=a[pos+2];
            reference[pos+3]=a[pos+3];
        }
    }
    fprintf(stderr,"waves=%u nonempty=%u first_nonzero=%u active=%u\\n",n/128,waves,first_not_zero,active);
    for(int j=0;j<2;j++){
        NSData *buf=[NSData dataWithBytes:(j?reference:a) length:n*4];
        NSString *file=[@(getenv("DEST")) stringByAppendingPathComponent:(j?@"expected":@"inputs")];
        check([buf writeToFile:file atomically:YES],nil,"save");
    }
''' +s[s.index('    uint32_t zero'):]
    (d/'live.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal','-I',root/'direct/src',d/'live.m','-o',d/'live'],check=True)
def run(label,variants):
    import statistics
    dst=root/'msc/raw'/label
    dst.mkdir()
    for n in programs:
        path=dst/n;path.mkdir()
        libs=[d/('live_'+n+'_'+v+'.metallib') for v in variants]
        with (path/'samples.csv').open('w') as log,(path/'run.log').open('w') as err:
            sp.run([d/'live',*libs],env=dict(os.environ,PROGRAM=n,DEST=str(path),SLOT='5'),check=True,stdout=log,stderr=err)
        data=list(csv.DictReader((path/'samples.csv').open()))
        with (path/'extracted.log').open('w') as log:
            sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
        for k,lib in enumerate(libs):
            rows=[v for v in data if v['path']==str(lib)]
            mismatch=[sum(x!=y for x,y in zip(memoryview((path/'expected').read_bytes()).cast('I')[j::4],memoryview((path/f'{k+1}.out').read_bytes()).cast('I')[j::4])) for j in range(4)]
            assert len(rows)==14 and all(int(row['errors'])==sum(mismatch) for row in rows)
            print(n,variants[k],mismatch,round(statistics.median(float(r['us']) for r in rows[2:]),3),flush=True)
if __name__=='__main__':
    harness()
    if len(sys.argv)>1:run(sys.argv[1],sys.argv[2:] or ['base','fixed'])
