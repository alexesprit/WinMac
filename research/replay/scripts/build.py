"""Instrument a disposable copy of the PR71 replay with local A/B support."""
from pathlib import Path
import subprocess as sp, shutil
base=Path(__file__).resolve().parents[1]
out=base/'artifacts'/'tool'
out.mkdir(exist_ok=True)
rev='8d32b8d'
sp.run(['tar','-xf','-','-C',out],input=sp.check_output(['git','-C',base.parents[1],'archive',rev,'tools/metal/frame-replay','tools/metal/bridge','tools/macos/frame-replay.sh','tools/macos/metal-bridge.sh']),check=True)
src=out/'tools/metal/frame-replay'
def edit(file,old,new):
    f=src/file;s=f.read_text()
    assert s.count(old)==1,(file,old)
    f.write_text(s.replace(old,new))
edit('main.m','static NSString *absolute_path',(base/'src/archive.h').read_text()+'\nstatic NSString *absolute_path')
for file,var,path in [('mask-replay.h','original','path'),('mask-lighting.h','state','file')]:
    old=f'id<MTLComputePipelineState> {var}=[gpu newComputePipelineStateWithDescriptor:descriptor options:0'
    edit(file,old,f'studyArchive(gpu,descriptor,{path});\n    '+old[:-1]+'MTLPipelineOptionFailOnBinaryArchiveMiss')
edit('matmul-dxil.h','originalPipeline(id<MTLDevice> gpu)','originalPipeline(id<MTLDevice> gpu, BOOL alternate)')
edit('matmul-dxil.h','environment[@"WINMAC_REPLAY_METALLIB"]','environment[alternate ? @"WINMAC_REPLAY_CANDIDATE" : @"WINMAC_REPLAY_METALLIB"]')
edit('matmul-dxil.h','mmPipeline(function,NO);','''nil;
    MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
    desc.computeFunction=function;
    desc.requiredThreadsPerThreadgroup=MTLSizeMake(16,16,1);
    desc.maxTotalThreadsPerThreadgroup=256;
    studyArchive(gpu,desc,path);
    pipeline=[gpu newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];''')
f='matmul-layout.h'
edit(f,'@[@"dxil",@"half4",@"reference"]','@[@"dxil",@"candidate",@"half4",@"reference"]')
edit(f,'BOOL converted=[mode','BOOL converted=[mode isEqual:@"candidate"] || [mode')
edit(f,'originalPipeline(gpu)','originalPipeline(gpu,[mode isEqual:@"candidate"])')
edit(f,'@"e78e489732c0cf68"','@"external-see-manifest"')
edit(f,'stats[@"diff"]=diff;', 'stats[@"samples_ms"]=results[mode][@"times"]; stats[@"diff"]=diff;')
edit(f,'@[@"dxil",@"candidate",@"half4",@"reference"]','(getenv("STUDY_DIRECT") ? @[@"dxil",@"candidate",@"direct",@"reference"] : @[@"dxil",@"candidate",@"half4",@"reference"])')
edit(f,'id<MTLComputePipelineState> state=converted ? originalPipeline(gpu,[mode isEqual:@"candidate"]) :\n            [gpu newComputePipelineStateWithFunction:function error:&error];','''id<MTLComputePipelineState> state=nil;
        if (converted) state=originalPipeline(gpu,[mode isEqual:@"candidate"]);
        else if (getenv("STUDY_DIRECT") && ([mode isEqual:@"direct"] || [mode isEqual:@"reference"])) {
            NSString *p=@(getenv("STUDY_DIRECT"));
            if ([mode isEqual:@"direct"]) {
                id<MTLLibrary> alt=[gpu newLibraryWithURL:[NSURL fileURLWithPath:p] error:&error];
                check(alt!=nil,error.description);
                function=[alt newFunctionWithName:@"gemm"];
            } else p=[p stringByAppendingString:@".reference"];
            MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
            desc.computeFunction=function;
            desc.requiredThreadsPerThreadgroup=MTLSizeMake(16,16,1);
            desc.maxTotalThreadsPerThreadgroup=256;
            studyArchive(gpu,desc,p);
            state=[gpu newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
        } else state=[gpu newComputePipelineStateWithFunction:function error:&error];''')
# Run just the original compilation block. No runtime setup or cache edits.
script=(out/'tools/macos/frame-replay.sh').read_text().split('if [ "${1:-}" = trace')[0]
build=out/'tools/macos/build-local.sh'
build.write_text(script)
sp.run(['bash',build],check=True)
