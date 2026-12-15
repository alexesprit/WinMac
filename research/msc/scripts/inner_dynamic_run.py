"""Vary the actual selected image, sampler and EXEC across the whole dispatch."""
from inner_dynamic import *
import inner_run,statistics
def harness():
    inner_run.build()
    s=(tree/'run.m').read_text().replace('Slot heap[33]', 'Slot heap[34]')
    s=s.replace('    Slot root[2]', '''    id<MTLBuffer> keys=[gpu newBufferWithLength:n*4 options:MTLResourceStorageModeShared];
    uint32_t *words=keys.contents;
    heap[33]=(Slot){keys.gpuAddress,0,n*4};
    Slot root[2]''')
    s=s.replace('[e useResource:x','[e useResource:keys usage:MTLResourceUsageRead];[e useResource:x')
    s=s[:s.index('    unsigned images')] + '''    puts("case,trial,name,us,errors,guards,active");
    {
        struct {const char *name;} f={getenv("FIXTURE")};
        const unsigned c=0;
        unsigned active=0,seed=0x56a7321u;
        unsigned dist=atoi(getenv("DIST"));
        BOOL masked=!!getenv("MASKED");
        for(unsigned i=0;i<n;i++){
            unsigned lane=i&31,wave=i>>5;
            unsigned r=seed=1664525u*seed+1013904223u;
            unsigned tex=(r>>24)&31,sampler=(r>>20)&3;
            BOOL live=!masked || (r>>31);
            if(dist==0){tex=wave&31; sampler=(wave>>5)&3;}
            if(dist==1){tex=(wave+(tex&1))&31; sampler=wave&3;}
            if(dist==2){tex=(wave+(tex&7))&31; sampler=(wave+(sampler&1))&3;}
            if(dist==3){tex=(wave+lane)&31;sampler=wave&3;}
            if(dist==4){tex=wave&31;}
            if(masked && wave<35){
                live=wave==32?NO:wave==33?YES:wave==34?!!(lane&1):lane==wave;
            }
            words[i]=tex|(sampler<<5)|(live<<7);
            active+=live;
            unsigned u=sampler==0?(lane?7:0):sampler==2?(lane&1?7:0):0;
            unsigned v=(sampler!=3 && lane)?7:0;
            float value=live?pixel(tex,u,v):0;
            memcpy(&want[i],&value,4);
        }
        save([NSString stringWithFormat:@"%s.inputs",f.name],words,4*n);
''' +s[s.index('        save([NSString stringWithFormat:@"%s.expected"'):]
    (tree/'dynamic.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal','-I',root/'msc/src',tree/'dynamic.m','-o',tree/'dynamic'],check=True)
def run(label,variants):
    path=raw/label;path.mkdir()
    with (path/'summary.csv').open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow('case variant median_us min_errors max_errors main_B active'.split())
        for c in labels:
            libs=[fixtures/f'tex_{c}_{v}.metallib' for v in variants]
            for j,name in enumerate(('uniform','two','mixed','unique','samplers','random')):
                f=c+'_'+name
                sample=path/(f+'.csv')
                env=dict(os.environ,DEST=str(path),FIXTURE=f,DIST=str(j))
                if c!='keys':env['MASKED']='1'
                with sample.open('w') as log,(path/(f+'.log')).open('w') as err:
                    sp.run([tree/'dynamic',*libs],env=env,stdout=log,stderr=err,check=True)
                if j==0:
                    with (path/'archives.log').open('a') as log:
                        sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
                rows=list(csv.DictReader(sample.open()))
                for v,l in zip(variants,libs):
                    group=[r for r in rows if r['name']==l.stem]
                    assert all(r['guards']=='0' for r in group)
                    median=statistics.median(float(r['us']) for r in group if int(r['trial'])>=2)
                    errors=[int(r['errors']) for r in group]
                    line=[f,v,round(median,4),min(errors),max(errors),Path(str(l)+'.archive.bin').stat().st_size,group[0]['active']]
                    w.writerow(line)
                    print(*line,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':harness()
    else:run(sys.argv[1],sys.argv[2:] or ['base40','inner40'])
