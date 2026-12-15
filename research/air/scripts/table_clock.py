"""Time the four read implementations, rotating them with the retained timestamp host."""
from table_repeat import *
import bank_nested as nested,bank_time as bt
clock=out/'table-clock'
ts=notes/'times'
ts.mkdir(exist_ok=True)
def timing_host():
    src=nested.source_nested()
    i=src.index('        auto source=');j=src.index('        auto d=[MTLComputePipelineDescriptor',i)
    old=src[i:j].replace('auto lib=[dev','lib=[dev')
    src=src[:i]+'''        id<MTLLibrary> lib=nil;
        if([[NSFileManager defaultManager] fileExistsAtPath:[prefix stringByAppendingString:@".metal"]]){
'''+old+'''        }else{
            auto path=[prefix stringByAppendingString:@".metallib"];
            lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];check(lib!=nil,error);
        }
'''+src[j:]
    i=src.index('        U h=i^in');j=src.index('    }',i)
    return src[:i]+'''        U h=i+17u;
        for(U j=0;j<words;j++)h=h*16777619u^in[128+((i+320u*j)&8191u)];
        expected[i]=h;
'''+src[j:]
def validate(p,n,g):
    data=p.read_bytes();total=g*64
    assert len(data)==4*(total+64) and data[-256:]==b'\xcc'*256
    for i in [0,1,31,32,63,64,8191,8192,total//2,total-1]:
        if i>=total:continue
        v=i+17
        for j in range(n):v=(v*16777619&0xffffffff)^meta.val(128+((i+320*j)&8191))
        assert v==struct.unpack_from('<I',data,i*4)[0]
env=dict(vars(bt),timer=clock,source_clock=timing_host,ts=ts,dest=out,validate=validate)
build_clock=FunctionType(bt.build_clock.__code__,env)
panel=FunctionType(bt.run_panel.__code__,env)
def run(task,groups,keys=scopes,levels=amounts):
    rows=[]
    for count in levels:
        for mode in keys:
            for rev in [0,1]:
                rows+=panel(task,mode,count,groups,rev,arms,lambda n,k:case(n,mode,k))
    save(ts/f'capture-{groups}.csv','mode n groups reverse tag base us paired wins lo hi samples ref',rows,task)
    for n in levels:
        for k in arms[1:]:
            a=[r for r in rows if r[1]==n and r[4]==k]
            print(n,k,len(a),round(bt.median(r[7] for r in a),3))
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    assert task in ('run','audit')
    for step in steps:
        if step=='build':build_clock(task)
        else:run(task,int(step))
