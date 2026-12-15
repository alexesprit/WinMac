"""Bring the existing RT mask harness to HLSL/MSC and AIR alternatives."""
from mask_source import *
import re,json
sys.path.insert(0,str(base/'air/scripts'))
from passes import write
work=base/'rt/artifacts'
runner=work/'compare-masks'
def variants():
    # Deliberate synthetic control. In all1 it is wrong to change the union
    # to the local mask. Emit both anyway to test recognition of the precondition.
    for k in ['pass','all']:
        src=str(d/('profile_'+k+'1'))
        text=Path(src+'-typed.original.ll').read_text()
        for mode in ['uniform','lane']:
            ops=['simd_broadcast_first']+(['simd_or'] if mode=='lane' else [])
            result=text
            for op in ops:
                pattern=r'call i32 @air\.'+op+r'\.u\.i32\(i32 (%[-.\w]+)\)'
                result,n=re.subn(pattern,r'or i32 \1, 0',result)
                assert n==1
            write(src,src+'_'+mode,'verify',result)
def build():
    s=(work/'bench.m').read_text()
    s=s[:s.index('    id<MTLComputePipelineState> ps')] + '''
    NSString *dest=@(argv[2]);
    const int total=argc-3;
    NSMutableArray *ps=[NSMutableArray array];
    for(int i=0;i<total;i++){
        NSString *path=@(argv[3+i]);
        BOOL metal=[path hasPrefix:@"k"];
        id<MTLLibrary> module=metal ? lib : [d newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(module!=nil,err);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[module newFunctionWithName:metal?path:@"main"];
        desc.requiredThreadsPerThreadgroup=MTLSizeMake(64,1,1);
        desc.maxTotalThreadsPerThreadgroup=64;
        id<MTLBinaryArchive> ar=[d newBinaryArchiveWithDescriptor:[MTLBinaryArchiveDescriptor new] error:&err];
        check([ar addComputePipelineFunctionsWithDescriptor:desc error:&err],err);
        MTLBinaryArchiveDescriptor *read=[MTLBinaryArchiveDescriptor new];
        read.url=[NSURL fileURLWithPath:[dest stringByAppendingPathComponent:[path.lastPathComponent stringByAppendingString:@".archive"]]];
        check([ar serializeToURL:read.url error:&err],err);
        id<MTLBinaryArchive> hit=[d newBinaryArchiveWithDescriptor:read error:&err];check(hit!=nil,err);
        desc.binaryArchives=@[hit];
        id<MTLComputePipelineState> state=[d newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(state && state.threadExecutionWidth==32,err);
        [ps addObject:state];
    }
    '''+s[s.index('    id<MTLBuffer> m ='):]
    s=s.replace('N * 16 options','N * 16 + 256 options')
    s=s.replace('    void *ref = malloc(out.length);','''
    void *ref=malloc(total*out.length);
    check([[NSData dataWithBytes:t.contents length:t.length] writeToFile:[dest stringByAppendingPathComponent:@"table.bin"] atomically:YES],nil);
    uint64_t heap[]={m.gpuAddress,0,m.length,t.gpuAddress,0,t.length,out.gpuAddress,0,N*16};
    uint64_t zeros[8]={0};''')
    s=s.replace('for (unsigned s = 0; s < 2; s++)','''
      check([[NSData dataWithBytes:m.contents length:m.length] writeToFile:[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"input-%u.bin",c]] atomically:YES],nil);
      for (unsigned s = 1; s < 2; s++)''')
    s=s.replace('k < 6;','k < total;').replace('(int[]){1,2,3,6,7,8}[(k+r)%6]','(k+r)%total')
    s=s.replace('              [e setBuffer:m','''              if ([@(argv[j+3]) hasPrefix:@"k"]) {
              [e setBuffer:m''')
    s=s.replace('              for (int z = 0; z < B; z++)','''              } else {
                [e setBytes:heap length:sizeof heap atIndex:0];
                [e setBytes:zeros length:sizeof zeros atIndex:1];
                [e setBytes:zeros length:sizeof zeros atIndex:2];
                [e useResource:m usage:MTLResourceUsageRead];
                [e useResource:t usage:MTLResourceUsageRead];
                [e useResource:out usage:MTLResourceUsageWrite];
              }
              for (int z = 0; z < B; z++) {
                if(z)[e memoryBarrierWithScope:MTLBarrierScopeBuffers];''')
    s=s.replace('              [e endEncoding];','              }\n              [e endEncoding];')
    s=s[:s.index('              if (!r && !k)')] + '''
              for(int h=0;h<64;h++)check(((uint32_t*)out.contents)[4*N+h]==~0u,nil);
              unsigned char *saved=(unsigned char*)ref+j*out.length;
              if(!r){
                  memcpy(saved,out.contents,out.length);
                  NSString *file=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"output-%u-%d.bin",c,j]];
                  check([[NSData dataWithBytes:saved length:out.length] writeToFile:file atomically:YES],nil);
              } else check(!memcmp(saved,out.contents,out.length),nil);
''' + s[s.index('              if (r)\n'):]
    (work/'compare-masks.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',work/'compare-masks.m','-o',runner],check=True)
def paths():
    return ['k1','k3']+[str(d/('profile_'+v+'.metallib')) for v in ['pass1','pass2','pass3','pass5','pass1_uniform','pass1_lane','all1','all2','all3','all1_uniform','all1_lane']]
def run(label,args):
    dest=base/'rt/raw'/label
    dest.mkdir()
    (dest/'programs.json').write_text(json.dumps(args,indent=1))
    with (dest/'times.csv').open('w') as f,(dest/'run.log').open('w') as log:
        sp.run([runner,work/'mask.metal',dest,*args],check=True,stdout=f,stderr=log)
    with (dest/'extract.log').open('w') as f:
        sp.run([base/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],check=True,stdout=f)
if __name__=='__main__':
    if 'build' in sys.argv:variants();build()
    if 'run' in sys.argv:run(sys.argv[2],paths()[::(-1 if 'reverse' in sys.argv else 1)])
