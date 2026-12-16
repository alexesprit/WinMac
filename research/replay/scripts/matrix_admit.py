"""PR59 indirect fallback plus the isolation study snapshot, on a private host."""
from matrix_tensor_cases import *
frame=root.parent/'tools/metal/frame-replay'
native=frame/'matmul-native.h'
prguard=frame/'matmul-guard.metal'
guarded=['sgp08','mxp08','sgq08','mpq16','mpv16','sgf08','sgx08','sgm08','sgl08']
direct=['fp16','duplicate','sgt08','mxv08','sgw08','mpa16','mpe16']
keys=direct+guarded
def host_snapshot():
    file=study/'panel.m'
    assert sha(file)=='2a6e04ddc763d280b2ee885b135f14c83d1acfe39446284d47d0bb207370943f'
    text=file.read_text()
    text=text[text.index('#import <os/lock.h>'):text.index('static BOOL shared_dispatch')]
    text=once(text,'#define device dev','')
    text=once(text,'if (!shared_path()) return;\n    os_unfair_lock_lock(&shared_lock);\n    if (!shared_buffers)','os_unfair_lock_lock(&shared_lock);\n    if (!shared_buffers)')
    text=once(text,'if (!shared_path()) return;','')
    text=once(text,'NSMutableArray *resources, BOOL *shared_output)','NSMutableArray *resources, BOOL *shared_output,int which)')
    text=once(text,'(flags[i] != 8 && flags[i] != 0x80000008u)',
        '((flags[i]&0x7fffffffu)!=(which==1?2:8))')
    text=once(text,'(flags[i] == 8 ? MTLPixelFormatRGBA16Float : MTLPixelFormatRGBA16Uint)',
        '''(which==1?(flags[i]==2?MTLPixelFormatR16Float:MTLPixelFormatR16Uint):
                (flags[i]==8?MTLPixelFormatRGBA16Float:MTLPixelFormatRGBA16Uint))''')
    text=once(text,'view.width * 8 != length','view.width * (which==1?2:8) != length')
    text=once(text,'j == 1 && i == 2 && gpu','j == (which==1?0:1) && i == 2 && gpu')
    text=once(text,'flags[i] == 0x80000008u && entries[j].view == e.view','flags[i] == flags[j] && entries[j].view == e.view')
    return text
def indirect():
    text=native.read_text()
    assert sha(native)=='a3009cf1fd889234e0e0e166339b3fc99666bdba8d4b299a5716af97fb522185'
    pos=text.index('    [encoder dispatchThreadgroupsWithIndirectBuffer:')
    part=text[text.rindex('    [encoder memoryBarrierWithScope:',0,pos):text.index('    return YES;',pos)]
    assert part.count('memoryBarrierWithScope:')==2
    a,b=part.rsplit('[encoder memoryBarrierWithScope:',1)
    return (a+'if(extra)[encoder memoryBarrierWithScope:'+b).replace('[encoder ','[e ').replace('batch->routes','routes').replace('setComputePipelineState:original','setComputePipelineState:ps[h][0]')
def host_source():
    # Reuse the balanced scheduling runner, PSO descriptors, table and timing rules.
    span_fn=lambda n:0 if n in ('fp16','duplicate')else int(n[-2:])
    grid=adapt(host_grid,span=span_fn)
    code=grid(seq.source(),keys,True)
    code=once(code,'struct shared_args { uint32_t constants[8]; uint64_t types; };',host_snapshot())
    code=once(code,'    id<MTLFunction> f=[lib newFunctionWithName:entry];',
        '''    if(!strcmp(names[v],"sgx08")||!strcmp(names[v],"sgf08")||!strcmp(names[v],"sgm08")||!strcmp(names[v],"sgl08"))entry=@"sgp08";
    id<MTLFunction> f=[lib newFunctionWithName:entry];''')
    code=once(code,'static void sample(int h,',(src/'matrix_admit.inc').read_text()+'\nstatic void sample(int h,')
    code=once(code,' double start=now();',f''' BOOL use_guard=v>={len(direct)};
 BOOL extra=strcmp(names[v],"sgl08")!=0;
 if(use_guard)memset(routes.contents,0x5a,routes.length);
 double start=now();''')
    step=(src/'matrix_route_launch.inc').read_text()
    code=once(code,'int u=scaleFor(v,h); [e dispatchThreadgroups:MTLSizeMake(u,u*y,1) threadsPerThreadgroup:shapeFor(v,h)];',
        once(step,'// ORIGINAL_INDIRECT_AND_FENCE',indirect()))
    code=once(code,' capture(h,v,t,policy,fl,count);',' if(use_guard)evidence(h,v,t,count);\n capture(h,v,t,policy,fl,count);')
    code=once(code,'        config(h,j,fl);','''        config(h,j,fl);
        shared_track_buffer(cfg[j]);shared_track_buffer(types[j]);
        shared_track_view(tex[j][0]);shared_track_view(tex[j][1]);
        prepare_proof(h,j,&proof[j]);''')
    code=once(code,' answers=fopen("output.bin"', ' routes=buf(16*33);\n answers=fopen("output.bin"')
    return code
def policy_build(task,tag):
    f=data/tag/'guard.metal';l=raw/tag
    if task=='run':
        for p in f.parent,l:p.mkdir(exist_ok=True)
    base=data/'tt2/cases.metal'
    assert sha(prguard)=='93ce27e5f28e501cd7eb2d332d43c0ed54faa17ffe8c83a47dd7817a886565ee'
    assign(task,f,base.read_text()+(src/'matrix_admit.metal').read_text())
    version(task,tag,'26.2',f,[base,'matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal',
                                'matrix_hardware.metal','matrix_admit.metal'])
    host(task,tag+'seq',host_source())
    save(l/'sources.csv','path hash',[[str(p),sha(p)]for p in [study/'panel.m',native,prguard,
                                                         src/'matrix_admit.inc',src/'matrix_route_launch.inc']],task)
def run_admission(task,tag,label,args,variants=keys,generate=host_source):
    link(task,tag,label,variants)
    run=adapt(execute,source=generate)
    run(task,label,tag,*map(int,args),keys=variants,driver=tag+'seq')
    out=raw/label
    tests=[]
    for row in (out/'load.log').read_text().splitlines():
        if not row.startswith('decisions,'):continue
        _,h,name,*counts=row.split(',');h=int(h)
        values=list(map(int,counts));total=33 if h else 15
        assert sum(values)==total and values[0]==(0 if name=='sgx08'else total*2//3 if name=='sgm08'else total)
        tests.append([h,name,*values])
    assert len(tests)==3*(len(variants)-len(direct))
    save(out/'decisions.csv','h arm pass snapshot format shape bounds overlap',tests,task)
    assert all(r['bad']=='0'for r in rows(out/'outputs.csv'))
if __name__=='__main__':
    task,tag,phase,*args=sys.argv[1:];locations(task)
    if phase=='build':policy_build(task,tag)
    else:run_admission(task,tag,phase,args)
