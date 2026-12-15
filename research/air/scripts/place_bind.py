"""Exercise the bridge's pooled slot 2 setter and separately bound sampler buffer."""
from place_duplicate import *
from place_grid import checked as original_grid
from place_duplicate import checks as original_checks
import place_duplicate as dup
bridge=root.parent/'tools/macos/metal-bridge.sh'
binpath=home/'bridge';logpath=out/'bridge'
for d in (binpath,logpath):d.mkdir(exist_ok=True)
def code():
    s=bridge.read_text()
    binder=s[s.index('struct bound_args {'):s.index('static NTSTATUS submit(void *p)',s.index('struct bound_args {'))]
    assert binder.count('bind_compute_args(')==1 and 'setBufferOffset:offset atIndex:2' in binder
    text=(space/'grid.mm').read_text()
    text=text.replace('using namespace Fixture;', 'using namespace Fixture;\nusing u64=uint64_t;\n'+binder)
    text=fd.model.replace(text,'    auto shape=MTLSizeMake(8,4,1);',r'''    auto shape=MTLSizeMake(8,4,1);
    auto pool=[dev newBufferWithLength:1048576 options:MTLResourceStorageModeShared|MTLResourceHazardTrackingModeUntracked];
    check(pool!=nil,@"pooled arguments");''')
    text=fd.model.replace(text,'    [keep addObject:stat];',r'''    [keep addObject:stat];
    auto boundSamplers=[dev newBufferWithBytes:s length:sizeof(s) options:0];
    check(boundSamplers && boundSamplers!=stat,@"sampler binding");
    static_assert(sizeof(uint64_t)==8);''')
    text=fd.model.replace(text,'''        [e setBytes:s length:sizeof(s) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];''',r'''        [e setBuffer:boundSamplers offset:0 atIndex:1];
        static_assert(sizeof(root)==48);
        int bound=0;
        u64 initialOffset=16*(1+(trial*count+j)%12);
        u64 used=initialOffset;
        // The previous command finished before any pool bytes are reused.
        uint8_t *bytes=(uint8_t*)pool.contents;
        memset(bytes,0,initialOffset+repeat*48);''')
    text=fd.model.replace(text,'            [e setBuffer:heaps[l] offset:0 atIndex:0];',r'''            [e setBuffer:heaps[l] offset:0 atIndex:0];
            bind_compute_args(e,root,sizeof(root),pool,bytes,pool.length,&used,&bound,nullptr);
            check(bound && used==initialOffset+48*(l+1) && !memcmp(bytes+used-48,root,48),@"root binding");''')
    return text,binder
def build_bridge(task):
    build('audit')
    src,helper=code()
    p=binpath/'grid.mm'
    result=[]
    for priv in (0,1):
        exe=binpath/f'grid{priv}'
        if task=='run' and not exe.exists():
            p.write_text(src)
            subprocess.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={priv}',
                            '-I',fd.fa,'-I',root/'rt/src','-framework','Foundation','-framework','Metal',p,'-o',exe],check=True)
        assert p.read_text()==src
        result.append([priv,sha(bridge),hashlib.sha256(helper.encode()).hexdigest(),sha(p),sha(exe)])
    save(logpath/'build.csv','private bridge helper source exe',result,task)
def private(fn):
    return FunctionType(fn.__code__,dict(fn.__globals__,fa=binpath,fr=logpath),argdefs=fn.__defaults__)
fn_grid=FunctionType(original_grid.__code__,dict(original_grid.__globals__,space=binpath,ledger=logpath,
                                                invoke=private(fd.invoke),validate=private(fd.provenance)))
fn_check=FunctionType(original_checks.__code__,dict(original_checks.__globals__,checked=fn_grid),
                      argdefs=original_checks.__defaults__)
def panel_bridge(task,sets,keys):
    build_bridge('audit')
    fd.model.build('audit')
    data=[]
    for h,case,mask,priv in fd.panels():
        if keys and h[:4] not in keys:continue
        for rev in (0,1):data.extend(fn_check(task,h,case,mask,priv,rev,sets))
    assert data
    if not keys:save(logpath/f'controls-msc-heap-{sets}.csv',fields,data,task)
if __name__=='__main__':
    task,action,*keys=sys.argv[1:]
    if action=='build':build_bridge(task)
    else:panel_bridge(task,int(action),keys)
