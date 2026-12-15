"""Extend the prior balanced dockside sequence with the exact matrix controls."""
from matrix_device import *
serial=['fp16','six','sg16','mp16','sg32','mp32','sgstep','mpstep','msl','duplicate']
def source():
    assert sha(study/'sequence.inc')=='a713d68fbea4958b6c73c31c1cba62201b2984156131f9fc0a56a9695150a356'
    s=fixture_host().split('static void run(int,')[0]+'''
struct shared_args { uint32_t constants[8]; uint64_t types; };
'''
    old=(study/'sequence.inc').read_text()
    old=once(old,' shared_track_buffer(cfg[j]);shared_track_buffer(types[j]);','')
    old=once(old,'shared_track_view(tex[j][i]);','')
    a,b=old.split('static void sample(')
    b='static void sample('+b[:b.index('int main()')]
    b=once(b,' if(t==-2)for(int j=0;j<count;j++)memcpy(a[j].contents,initC[j].bytes,W*2);',
        ' for(int j=0;j<count;j++)memcpy((char*)a[j].contents+64000,(const char*)initC[j].bytes+64000,2*m[j]*n[j]);')
    b=once(b,' u64 before=atomic_load(&shared_completed);','')
    b=b[:b.index('   if(!h && v==1){')]+'   {'+b[b.index('    [e setComputePipelineState:'):]
    b=b[:b.index(' if(!h&&v==1)')]+' capture(h,v,t,policy,fl,count);\n'+b[b.index(' if(t>=0)printf'):]
    main='''
int main(int argc,const char**argv){@autoreleasepool{
 dev=MTLCreateSystemDefaultDevice();queue=[dev newCommandQueue];check(queue!=nil,@"GPU");
 check(argc>=8,@"fl policy trials order and variants");
 int fl=atoi(argv[1]),p=atoi(argv[2]),trials=atoi(argv[3]),reverse=atoi(argv[4]),nvar=argc-5;
 check((nvar%2)==0 && nvar<=32 && trials%nvar==0,@"balanced");
 fprintf(stderr,"%s dispatchCounters=%d\\n",dev.name.UTF8String,
     [dev supportsCounterSampling:MTLCounterSamplingPointAtDispatchBoundary]);
 answers=fopen("output.bin","wbx");check(answers!=NULL,@"new output");
 puts("shader,float,policy,trial,variant,gpu_us,cpu_encode_us");
 for(int k=0;k<3;k++){
    int h=reverse?2-k:k;
    for(int v=0;v<nvar;v++){names[v]=argv[5+v];load(h,v);}
    for(int j=0;j<(h?33:15);j++){
        config(h,j,fl);
        initC[j]=[NSData dataWithBytes:a[j].contents length:W*2];
        savedB[j]=[NSData dataWithBytes:b[j].contents length:W*2];
    }
    for(int v=0;v<nvar;v++)sample(h,v,-2,p,fl);
    for(int t=0;t<4;t++)for(int i=0;i<nvar;i++)sample(h,(t+i)%nvar,-1,p,fl);
    for(int t=0;t<trials;t++)for(int i=0;i<nvar;i++){
        // A balanced Latin square. Complement labels in the second cohort.
        int offset=(i%2)?(i+1)/2:nvar-i/2;
        int v=(offset+t)%nvar;
        sample(h,reverse?nvar-1-v:v,t,p,fl);
    }
    fflush(stdout);
 }
 check(fclose(answers)==0,@"flushing outputs");
}}
'''
    return s+a+(src/'matrix_schedule.inc').read_text()+b+main
def execute(task,label,tag,fl,policy,trials,reverse,keys=serial,driver='seq'):
    d=data/label;logs=raw/label
    if task=='run':
        for item in d,logs:item.mkdir(exist_ok=True)
    f,exe=host('audit',driver,source())
    manifest={}
    for h in range(3):
        for name in keys:
            path=lib(h,'fp16'if name=='duplicate'else name,tag)
            q=d/f'h{h}-{name}.metallib'
            assign(task,q,path.read_bytes())
            manifest[q.name]=sha(q)
    args=list(map(str,[exe,fl,policy,trials,reverse,*keys]))
    assign(task,logs/'manifest.json',json.dumps(dict(args=args,binary=sha(exe),source=sha(f),inputs=manifest),indent=2))
    result=logs/'timing.csv';tracefile=logs/'load.log'
    if task=='run' and not result.exists():
        held=view_combo.lock()
        env={key:v for key,v in os.environ.items()if not key.startswith(('MTL_','WINMAC_','STUDY_'))}
        with result.open('x')as a,tracefile.open('x')as b:
            sp.run(args,cwd=d,env=env,stdout=a,stderr=b,timeout=240,check=True)
    trace0=tracefile.read_text()
    assert trace0.startswith('Apple M5 Pro') and trace0.count('load,')==3*len(keys)
    checks=[[int(v)for v in l.split(',')[1:]]for l in trace0.splitlines()if l.startswith('checked,')]
    assert len(checks)==3*len(keys)
    output=[]
    with (d/'output.bin').open('rb')as f:
        for h,fmt,p,v,count,bad in checks:
            assert fmt==fl and p==policy and count==(33 if h else 15)
            if v==0:answers=[]
            total=0
            for j in range(count):
                m,k,n=([9,21,30][j%3],32,3 if h==1 else 32)if h else (50,128,128 if j<12 else 32)
                blob=f.read(m*n*2);assert len(blob)==2*m*n
                if v==0:answers.append(blob)
                dif=error_metrics(blob,answers[j]);total+=dif[0]
                output.append([h,j,m,k,n,keys[v],m*n,*dif,hashlib.sha256(blob).hexdigest()])
            assert total==bad
        assert not f.read(1)
    save(logs/'outputs.csv','h j m k n kernel words bad nonfinite zeros ulp abs first got want digest',output,task)
    summary=[]
    tests=rows(result)
    for h in range(3):
        subset=[r for r in tests if int(r['shader'])==h]
        n=len(keys);assert len(subset)==n*trials
        adjacent=Counter();rank=Counter()
        for t in range(trials):
            block=subset[t*n:t*n+n]
            assert all(int(r['trial'])==t and int(r['float'])==fl and int(r['policy'])==policy for r in block)
            order=[int(r['variant'])for r in block]
            assert sorted(order)==list(range(n))
            adjacent.update(zip(order,order[1:]));rank.update(enumerate(order))
        assert len(adjacent)==n*(n-1)and len(rank)==n*n and set(adjacent.values())==set(rank.values())=={trials//n}
        for i,key in enumerate(keys):
            v=[r for r in subset if int(r['variant'])==i]
            gpu=[float(r['gpu_us'])for r in v];cpu=[float(r['cpu_encode_us'])for r in v]
            if i==0:ref=gpu
            paired=[100*(b/a-1)for a,b in zip(ref,gpu,strict=True)]
            assert min(gpu)>0 and min(cpu)>0
            dif=sum(r[7]for r in output if r[0]==h and r[5]==key)
            summary.append([h,key,trials,median(gpu),median(cpu),median(paired),sum(t<0 for t in paired),dif])
        print(label,h,'us',' '.join(f'{v[1]}={v[3]:.1f}({v[-1]})'for v in summary if v[0]==h))
    save(logs/'medians.csv','h variant n gpu cpu paired wins changed',summary,task)
    save(logs/'identity.csv','name sha256',[[p.name,sha(p)]for p in [result,tracefile,d/'output.bin',*sorted(d.glob('*.archive'))]],task)
if __name__=='__main__':
    task,label,*rest=sys.argv[1:]
    locations(task)
    if label=='build':host(task,'seq',source())
    else:execute(task,label,rest[0],*map(int,rest[1:]))
