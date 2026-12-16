"""Extend the working feasibility harness to isolated, fully controlled matrix ops."""
from matrix_native import *
from fc_control import once
import view_combo,struct
schema='name path in_type out_type m n k count add layout coop'
def programs0():
    for t,u in [('h','h'),('h','f'),('f','f'),('b','f')]:
        for count,init,mode in ([(0,1,0),(1,0,0),(1,1,0),(2,0,0),(2,1,0),(4,1,0),(8,1,0)]+
                              [(1,j,k)for k in [1,2,3,4,5]for j in [0,1]]):
            yield [f's{t}{u}{count}{init}{mode}','sg',t,u,8,8,8,count,init,mode,0]
    for t,u in [('h','h'),('h','f'),('f','f'),('b','f')]:
        for m,n,k in [(8,16,16),(16,16,16),(16,16,32),(32,32,32)]:
            for add,coop,variant in [(0,0,0),(1,0,0),(0,1,0),(0,1,4)]:
                yield [f't{t}{u}_{m}_{n}_{k}_{add}{coop}{variant}','mp',t,u,m,n,k,1,add,variant,coop]
def metal(cases):
    types=dict(f='float',h='half',b='bfloat')
    code=(agx/'src/matrix_probe.metal').read_text()
    for name,kind,t,u,m,n,k,c,add,mode,coop in cases:
        if kind=='sg':code+=f'S({name},{types[t]},{types[u]},{c},{add},{mode})\n'
        else:code+=f'TENSOR({name},{types[t]},{types[u]},{m},{n},{k},{add},{coop},{int(mode==4)})\n'
    return code
def driver():
    s=(agx/'artifacts/probe.m').read_text()
    s=s[:s.index('        unsigned variant')]+'''        id<MTLLibrary> library=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
'''+s[s.index('        check(library != nil'):]
    s=s[:s.index('        id<MTLBuffer> input')]+'''        NSData *bytes=[NSData dataWithContentsOfFile:@(argv[3])];
        assert(bytes.length==12288+4608);
        id<MTLBuffer> input=[device newBufferWithBytes:bytes.bytes length:12288 options:MTLResourceStorageModeShared];
        id<MTLBuffer> output=[device newBufferWithBytes:(const char*)bytes.bytes+12288 length:4608 options:MTLResourceStorageModeShared];
        fprintf(stderr,"%s,%s,%lu,%lu\\\\n",device.name.UTF8String,argv[2],state.threadExecutionWidth,state.staticThreadgroupMemoryLength);
'''+s[s.index('        id<MTLCommandBuffer> cmd'):]
    s=once(s,'threadsPerThreadgroup:MTLSizeMake(64, 1, 1)','threadsPerThreadgroup:MTLSizeMake(32, 1, 1)')
    s=once(s,'        fwrite(output.contents,1,output.length,stdout);','''        assert(!memcmp(input.contents,bytes.bytes,input.length));
        assert(fwrite(output.contents,1,output.length,stdout)==output.length);''')
    return s
def build(task,tag,cases):
    out,log=dirs(task,tag)
    code=out/'ladder.metal';host=out/'probe.m'
    save(log/'cases.csv',schema,cases,task)
    assign(task,code,metal(cases));assign(task,host,driver())
    cc=shutil.which('metal');opt=shutil.which('metal-opt')
    commands=[['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal','probe.m','-o','probe'],
         [cc,'-std=metal4.0','-fno-fast-math','-mmacosx-version-min=26.2','-fmodules-cache-path='+str(data/'cache'),
          '-c','ladder.metal','-o','ladder.air'],[cc,'ladder.air','-o','ladder.metallib'],
         [opt,'-passes=verify','-S','ladder.air','-o','ladder.ll']]
    if task=='run'and not (log/'build.json').exists():
        with (log/'compile.log').open('x')as f:
            for cmd in commands:sp.run(cmd,cwd=out,stdout=f,stderr=sp.STDOUT,check=True,timeout=180)
    paths=[host,code,out/'ladder.air',out/'ladder.metallib',out/'ladder.ll',out/'probe',Path(cc),Path(opt),tool,agx/'artifacts/probe.m']
    assign(task,log/'build.json',json.dumps(dict(commands=commands,hashes={str(x):sha(x)for x in paths}),indent=2))
    return out,log

def pack(t,v):
    if t=='b':
        x=struct.pack('<f',v);assert x[:2]==b'\0\0'
        return x[2:]
    return struct.pack('<'+('e'if t=='h'else 'f'),v)
def inputs(r,seed=0):
    name,kind,t,u,m,n,k,count,add,mode,coop=r
    state=12345+seed
    def array(n):
        nonlocal state
        xs=[]
        for i in range(n):
            state=(1664525*state+1013904223)&0xffffffff
            xs.append((state>>19)%7-3)
        return xs
    a=array(m*k);b=array(k*n);c=array(m*n)
    def encode(xs,form):return b''.join(pack(form,x)for x in xs)
    raw=b''.join(encode(x,form).ljust(4096,b'\x5a')for x,form in [(a,t),(b,t),(c,u)])
    def block(x):return b'\xcc'*256+x.ljust(4352,b'\xcc')
    start=block(encode(c,u)) if count else block(b'')
    # C in the input matters to SG, while MPP accumulates into destination C.
    def term(i,j,z):
        if mode==1:return b[i*k+z]*a[z*n+j]
        if mode==2:return a[i*k+z]*a[z*n+j]
        return a[z*m+i if mode==3 else i*k+z]*b[j*k+z if mode==4 else z*n+j]
    values=[count*sum(term(i,j,z)for z in range(k))+(c[i*n+j]if add else 0) for i in range(m)for j in range(n)]
    assert max(map(abs,values))<=2048
    return raw+start,block(encode(values,u))
def execute(task,r,out,log,stem,path,mode='write',target=None,seed=0):
    src,expected=inputs(target or r,seed)
    if target:
        assert inputs(r,seed)[0]==src and inputs(r,seed)[1]!=expected
    inp=out/(stem+'.in');dest=out/(stem+'.out')
    assign(task,inp,src)
    cmd=[out/'probe',out/'ladder.metallib',r[0],inp,path,mode]
    if task=='run'and not dest.exists():
        assert mode=='load'or not path.exists()
        with (log/(stem+'.gpu')).open('x')as f:
            q=sp.run(cmd,cwd=out,check=True,capture_output=False,stdout=sp.PIPE,stderr=f,timeout=45)
        assign(task,dest,q.stdout)
    got=dest.read_bytes()
    assert (log/(stem+'.gpu')).read_text().startswith('Apple M5 Pro')
    assert len(got)==len(expected)==4608
    end=256+r[4]*r[5]*(4 if r[3]=='f'else 2)
    assert got[:256]==expected[:256]and got[end:]==expected[end:]
    return sum(x!=y for x,y in zip(got,expected,strict=True))
def run(task,tag,phase):
    cases=list(programs0())
    out,log=build(task,tag,cases)
    if phase=='build':return
    if phase=='pilot':cases=[r for r in cases if r[0]in ('shh100','shf100','shf110','shf810','sff100','sbf100','thf_16_16_16_000','thf_32_32_32_010','thf_16_16_16_100')]
    if task=='run':held=view_combo.lock()
    table=[]
    for r in cases:
        name=r[0];p=out/(name+'.archive')
        dif=execute(task,r,out,log,name,p)
        body,obj,rel=extract(task,p,out/name)
        table.append([name,r[4]*r[5],dif,len(body),*census(body),rel,sha(out/(name+'.bin')),sha(obj),sha(p),sha(out/(name+'.out'))])
        if dif or phase=='pilot':print(*table[-1][:-4],flush=True)
    save(log/(phase+'.csv'),'name words wrong_bytes length sg_even cf_even sg_odd cf_odd wg rel code obj archive digest',table,task)
    print(len(table),'checked',sum(x[1]for x in table),'words',sum(x[2]for x in table),'differing bytes')
if __name__=='__main__':
    task,tag,phase=sys.argv[1:];locations(task);run(task,tag,phase)
