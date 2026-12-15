"""Load offline Metal 4 archives, with the exact guarded mixed-layout host."""
from fc_pack import *
import fc_grid as grid
sys.path.insert(0,str(root/'scripts'))
import derived
from contextlib import nullcontext
launch=out4/'grid';loglaunch=log4/'grid'
def driver(trace):
    t=grid.driver(trace)
    t=once(t,'#include "fc_loading.h"',r'''#include "fc_four.h"
#include <CommonCrypto/CommonDigest.h>
#include <time.h>
static NSData *digest(NSData *b){
    uint8_t h[CC_SHA256_DIGEST_LENGTH];
    assert(b.length<=UINT32_MAX);
    CC_SHA256(b.bytes,(CC_LONG)b.length,h);
    return [NSData dataWithBytes:h length:sizeof(h)];
}
static uint64_t tick(){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);}''')
    t=once(t,'    id<MTLLibrary> lib=nil;',r'''    id<MTLLibrary> lib=nil;
    id<MTL4Archive> pack=nil;
    bool ready[10]={};
    assert(count==10);''')
    first=t.index('        if(i%5==0){')
    last=t.index('        check(ps && ps.threadExecutionWidth',first)
    t=t[:first]+r'''        uint64_t a=tick();
        if(i%5==0){
            lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
            check(lib && lib.functionNames.count==1,error);
            NSString *file=@(getenv(i?"FC_DIRECT":"FC_MSC"));
            pack=[dev newArchiveWithURL:[NSURL fileURLWithPath:file] error:&error];
            check(pack!=nil,error);
        }
        uint64_t b=tick();
        auto desc=fourDescriptor(lib,int(i%5)-1,shape);
        auto ps=[pack newComputePipelineStateWithDescriptor:desc error:&error];
        uint64_t c=tick();
        ready[i]=ps!=nil;
        fprintf(stderr,"pack %u %u %ld %llu %llu\n",i,ready[i],long(error.code),b-a,c-b);
        if(!ps){
            check(i%5!=0 && error.code==5,error);
            ps=states[(i/5)*5];
        }
'''+t[last:]
    t=once(t,'if(study_view_admit(key.data(),6,roots,8,words,8192))chosen=i;',
                'if(study_view_admit(key.data(),6,roots,8,words,8192) && ready[i])chosen=i;')
    t=once(t,'if(!l)check([values writeToFile:path','values=digest(values);\n            if(!l)check([values writeToFile:path')
    t=once(t,'@"gpu-%u-%u.bin"','@"gpu-%u-%u.sha256"')
    if trace:
        t=once(t,'@".records"','@".records.sha256"')
        t=once(t,'if(!trial && !l)check([bytes writeToFile:file','bytes=digest(bytes);\n                if(!trial && !l)check([bytes writeToFile:file')
    return t
def build_grid(task):
    if task=='run':
        for p in [launch,loglaunch]:p.mkdir(exist_ok=True)
    data=[]
    for trace,label in enumerate(['plain','trace']):
        p=launch/(label+'.mm')
        assign(task,p,driver(trace))
        for private in [0,1]:
            exe=launch/(label+str(private))
            if task=='run' and not exe.exists():
                sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-mmacosx-version-min=26.0',
                        f'-DSTUDY_PRIVATE={private}','-I',root/'replay/src','-I',src,'-I',mx.mix,
                        p,mx.mix/'libkeys.a','-framework','Metal','-framework','Foundation','-framework','Security','-liconv','-o',exe],check=True)
            data.append([label,private,sha(p),sha(src/'fc_four.h'),sha(mx.mix/'libkeys.a'),sha(exe)])
    save(loglaunch/'hosts.csv','mode private source header archive host',data,task)
def load(task,h,trace,partial,live):
    label=['plain','trace'][trace]
    private=mx.fd.family.index(h)%2
    tag=f'{h[:4]}-{label}-{partial}-{mx.line(live)}'
    kinds=[s+'-'+('base'if b==-1 else mx.line(b))for s in mx.compilers for b in keys4]
    def pick(h,k):return filename(h,mx.compilers[kinds.index(k)//5],trace)
    archives=[file4(filename(h,s,trace),partial)for s in mx.compilers]
    submit=md.bind(mx.fd.invoke,fa=launch,fr=loglaunch,prepare=md.arguments(h,kinds))
    checked=md.bind(mx.fd.provenance,fa=launch,fr=loglaunch)
    layout=mx.fm/(h+'.slots');exe=launch/(label+str(private))
    _,env=mx.valid(h)
    opts=dict(env,MIX_BITS=str(live),FC_MSC=str(archives[0]),FC_DIRECT=str(archives[1]))
    if task=='run' and not (loglaunch/tag).exists():
        submit(tag,h,'short',kinds,exe,layout,1024,1,1,private,stagefn=pick,env_add=opts)
    folder,rec,meta,*_=checked(tag)
    assert meta['kinds']==kinds and meta['hash']==h and meta['trials']==meta['sets']==1 and meta['groups']==1024
    assert meta['private']==private and meta['layout']==sha(layout) and meta['exe']==sha(exe)
    baseline=pg.identity(h,'short',1,private)
    inputs=json.loads((mx.fd.fr/baseline/'meta.json').read_text())
    assert meta['env']==dict(inputs['env'],**opts)
    assert struct.unpack('<1024I',(folder/'msc.list').read_bytes())==tuple(0x3f800000|j%32|((j//32)<<8)for j in range(1024))
    msg=(rec/'run.log').read_text()
    options=re.findall(r'^pack (\d+) (\d+) (\d+) (\d+) (\d+)$',msg,re.M)
    assert len(options)==10
    for idx,v in enumerate(options):
        i,ok,code,op,ns=map(int,v)
        assert i==idx and ok==int(not partial or i%5<=2) and code==(0 if ok else 5) and ns>0
    picks=re.findall(r'^view selected (\d+) (\d+) (\d+) (\d+) (\d+)$',msg,re.M)
    assert len(picks)==20
    compare=rows(grid.log/f'{h}-{label}-verify.csv')
    assert len(compare)==40
    checks=[]
    for event,row in zip(picks,rows(rec/'times.csv'),strict=True):
        trial,i,index,list_key,aux_key=map(int,event)
        assert trial==int(row['trial']) and i==int(row['index'])
        assert list_key==live&1 and aux_key==live>>1
        want=i%5-1
        selected=i if want==live and (not partial or want<2) else i//5*5
        assert selected==index
        if trial==0:continue
        name=kinds[i]
        lib=folder/(name+'.metallib')
        assert sha(lib)==sha(pick(h,name))
        if want!=-1:assert (folder/(name+'.metallib.gate')).read_bytes()==md.gate(h,want)
        ref,=[v for v in compare if int(v['live'])==live and int(v['request'])==i]
        images=[(folder/f'gpu-{i}-{j}.sha256').read_bytes().hex()for j in range(281,291)]
        assert images==[ref[f's{j}']for j in range(281,291)]
        digest=''
        if trace:
            digest=(folder/(name+'.records.sha256')).read_bytes().hex()
            assert digest==ref['trace']==sha(mx.mix/(h+'-'+mx.line(live)+'.bin'))
        checks.append([h,label,partial,live,i,index,sha(archives[i//5]),sha(lib),*options[i][1:],digest,*images])
    print(tag,'keyed',sum(v[5]%5!=0 for v in checks),'surfaces',len(checks)*10,flush=True)
    return checks
def run(task,h,trace,flags):
    modelref=f'rt/artifacts/family/model/wide-{h[:4]}-short-1-1024'
    with derived.window([modelref]) if derived.PATH.exists() else nullcontext():
        mx.ready('audit',h)
        checks=[]
        for partial in flags:
            for b in range(4):checks+=load(task,h,trace,partial,b)
    assert len(checks)==40*len(flags)
    save(loglaunch/f'{h}-{trace}-verify.csv','hash label partial live request selected pack lib hit code open_ns create_ns cpu '+' '.join(f's{j}'for j in range(281,291)),checks,task)
if __name__=='__main__':
    task,phase,*ids=sys.argv[1:]
    assert task in ('run','audit') and phase in ('build','trace','plain')
    build_grid(task if phase=='build' else 'audit')
    if phase!='build':
        if task=='run':held=mx.combo.lock()
        for h in mx.subset(ids):
            packs('audit',h)
            run(task,h,int(phase=='trace'),[0,1])
