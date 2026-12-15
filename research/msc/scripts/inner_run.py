"""Same textures as waterfall.m, with WinMac's 2-root descriptor ABI."""
from inner import *
import statistics
def build():
    s=(root/'msc/src/waterfall.m').read_text()
    s=s[:s.index('static uint32_t expected')]+s[s.index('int main('):]
    s=s.replace('const unsigned n=65536,guards=64;', 'const unsigned n=getenv("SINGLE")?32:65536,guards=64;')
    s=s.replace('    Slot heap[34]={{x.gpuAddress,0,x.length},{y.gpuAddress,0,n*4}},samp[4]={0};','''    Slot heap[33]={0},samp[4]={0};
    heap[32]=(Slot){y.gpuAddress,0,n*4};
    memset(input,0,x.length);
    Slot root[2]={{x.gpuAddress,0,x.length},{x.gpuAddress,0,x.length}};''')
    s=s.replace('heap[i+2]','heap[i]').replace('MTLSamplerAddressModeClampToZero','MTLSamplerAddressModeRepeat')
    s=s.replace('sd.tAddressMode=MTLSamplerAddressModeClampToEdge;', 'sd.tAddressMode=i==3?MTLSamplerAddressModeRepeat:MTLSamplerAddressModeClampToEdge;')
    s=s[:s.index('    struct Fixture')]+'''    unsigned images=atoi(getenv("IMAGES")),samplerCount=atoi(getenv("SAMPLERS"));
    puts("case,trial,name,us,errors,guards,active");
    {
        struct {const char *name;} f={getenv("FIXTURE")};
        const unsigned c=0,active=n;
        for(unsigned i=0;i<n;i++){
            unsigned lane=i%32;
            unsigned tex=lane%images,sampler=(lane/images)%samplerCount;
            unsigned u=sampler==0?(lane?7:0):sampler==2?(lane&1?7:0):0;
            unsigned v=(sampler!=3 && lane)?7:0;
            float value=pixel(tex,u,v);
            memcpy(&want[i],&value,4);
        }
''' +s[s.index('        save([NSString stringWithFormat:@"%s.expected"'):]
    s=s.replace('            uint32_t zero[16]={0};','').replace('setBytes:zero length:sizeof zero','setBytes:root length:sizeof root')
    s=s.replace('32,1,1) threadsPerThreadgroup','32,1,1) threadsPerThreadgroup')
    (tree/'run.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal','-I',root/'msc/src',tree/'run.m','-o',tree/'run'],check=True)
def run(label,variants):
    path=raw/label;path.mkdir()
    with (path/'summary.csv').open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow('case variant median_us min_errors max_errors main_B'.split())
        for c,(images,samplers) in zip(cases,[(1,1),(2,1),(8,1),(32,1),(4,2),(8,4)]):
            libs=[fixtures/f'tex_{c}_{v}.metallib' for v in variants]
            sample=path/(c+'.csv')
            with sample.open('w') as log,(path/(c+'.log')).open('w') as err:
                sp.run([tree/'run',*libs],env=dict(os.environ,DEST=str(path),FIXTURE=c,IMAGES=str(images),SAMPLERS=str(samplers)),stdout=log,stderr=err,check=True)
            with (path/'archives.log').open('a') as log:
                sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
            rows=list(csv.DictReader(sample.open()))
            for v,l in zip(variants,libs):
                group=[r for r in rows if r['name']==l.stem]
                assert all(r['guards']=='0' for r in group)
                median=statistics.median(float(r['us']) for r in group if int(r['trial'])>=2)
                errors=[int(r['errors']) for r in group]
                line=[c,v,round(median,4),min(errors),max(errors),Path(str(l)+'.archive.bin').stat().st_size]
                w.writerow(line)
                print(*line,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:run(sys.argv[1],sys.argv[2:] or ['base40','inner40'])
