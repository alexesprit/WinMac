// Private driver for the preserved native-abc bench.m. The run() and
// reference() implementations are imported by shape_bench.py.
static const char *names[32];
static BOOL direct(uint v) { return !strncmp(names[v], "direct", 6); }
static void load(int h, int v) {
    NSString *file=[NSString stringWithFormat:@"h%d-%s.metallib",h,names[v]];
    NSError *err=nil;
    id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:file] error:&err];
    check(lib!=nil,err);
    NSString *entry=direct(v)?@"gemm":(!strncmp(names[v],"msl",3)?
        @[@"wide64",@"narrow32",@"wide32"][h]:@"main");
    id<MTLFunction> f=[lib newFunctionWithName:entry];
    check(f!=nil,file);
    MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
    int t = h ? 8 : 16;
    d.computeFunction=f;
    d.requiredThreadsPerThreadgroup=MTLSizeMake(t,t,1);
    d.maxTotalThreadsPerThreadgroup=t*t;
    studyArchive(dev,d,file);
    id<MTLComputePipelineState> p=[dev newComputePipelineStateWithDescriptor:d
        options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
    check(p!=nil,err);
    ps[h][v]=p;
    fprintf(stderr,"load,%d,%s,%lu,%lu,%lu\n",h,names[v],
        p.threadExecutionWidth,p.maxTotalThreadsPerThreadgroup,p.staticThreadgroupMemoryLength);
}

static void run(int,int,int,int,int,int,int,int,int,int);
static FILE *outputs;

int main(int argc,char **argv) {
  @autoreleasepool {
    dev=MTLCreateSystemDefaultDevice();
    queue=[dev newCommandQueue];
    check(queue!=nil,@"GPU");
    check(argc==2,@"Expected a fresh output path");
    outputs=fopen(argv[1],"wbx");
    check(outputs!=NULL,@"opening outputs file");
    fprintf(stderr,"%s dispatchCounters=%d\n",dev.name.UTF8String,
        [dev supportsCounterSampling:MTLCounterSamplingPointAtDispatchBoundary]);
    int v,h,m,k,n,s,mode,trial,reps;
    char label[64];
    puts("shader,kernel,m,k,n,slice,mode,batch,trial,reps,us,diff,guard,maxabs,vs_capture");
    // All plan rows are generated locally from the verified frequency table.
    while (scanf("%d %63s %d %d %d %d %d %d %d %d",&v,label,&h,&m,&k,&n,&s,&mode,&trial,&reps)==10) {
        check(v>=0 && v<32 && h>=0 && h<=2 && reps>0,@"range");
        if (!names[v]) names[v]=strdup(label);
        check(!strcmp(names[v],label),@"variant ID changed");
        if (!ps[h][v]) load(h,v);
        run(h,v,m,k,n,s,mode,trial,1,reps);
        fflush(stdout);
    }
    check(feof(stdin) && !ferror(stdin),@"input plan");
    check(fclose(outputs)==0,@"output flush");
  }
  return 0;
}
