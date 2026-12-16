"""Blit real, valid parameters after descriptor validation. Check the indirect route."""
from matrix_admit import *
picked=['fp16','duplicate','sgp08','mxp08','sgq08','mpq16','mpv16','sgl08']
def late():
    code=host_source()
    code=once(code,' BOOL use_guard=v>=7;',' BOOL use_guard=v>=2;')
    a=code.index('static int probe_code(');b=code.index('static void evidence(',a)
    code=code[:a]+'''static int probe_code(const char *variant,int j){return j%2?3:0;}
static id<MTLBuffer> configCopy[33];
'''+code[b:]
    # The expected route above is solely a post-execution check. The GPU
    # cannot see that value. The guard sees zero test bits on every dispatch.
    a=code.index('       int test=probe_code(');b=code.index('       NSUInteger offset=',a)
    code=code[:a]+'''       check(copy.test==0,@"no artificial fault");
'''+code[b:]
    code=once(code,'        prepare_proof(h,j,&proof[j]);','''        prepare_proof(h,j,&proof[j]);
        configCopy[j]=buf(32);
        memcpy(configCopy[j].contents,cfg[j].contents,32);
        if(j%2)((uint32_t*)configCopy[j].contents)[5]/=2;''')
    code=once(code,' id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];',
    ''' id<MTLBlitCommandEncoder> blit=[cb blitCommandEncoder];
 for(int j=0;j<count;j++)
    [blit copyFromBuffer:configCopy[j] sourceOffset:0 toBuffer:cfg[j] destinationOffset:0 size:32];
 [blit endEncoding];
 id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];''')
    code=once(code,' capture(h,v,t,policy,fl,count);',''' for(int j=0;j<count;j++)check(!memcmp(configCopy[j].contents,cfg[j].contents,32),@"late constants");
 capture(h,v,t,policy,fl,count);''')
    return code
def test_late(task,tag,label):
    if label=='build':
        host(task,tag+'late',late())
        return
    link(task,tag,label,picked)
    run=adapt(execute,source=late)
    run(task,label,tag,0,2,8,0,keys=picked,driver=tag+'late')
    out=raw/label
    summary=[]
    for row in (out/'load.log').read_text().splitlines():
        if not row.startswith('decisions,'):continue
        _,h,name,*counts=row.split(',');h=int(h);total=33 if h else 15
        assert list(map(int,counts))==[total-total//2,0,0,total//2,0,0]
        summary.append([h,name,*counts])
    assert len(summary)==3*(len(picked)-2)
    save(out/'decisions.csv','h arm pass snapshot format shape bounds overlap',summary,task)
    stock={(r['h'],r['j']):r['digest']for r in rows(raw/'guardI/outputs.csv')if r['kernel']=='fp16'}
    table=[]
    for v in rows(out/'outputs.csv'):
        assert v['bad']=='0'
        h,j=v['h'],v['j']
        changed=v['digest']!=stock[h,j]
        assert changed==bool(int(j)%2)
        table.append([h,j,v['kernel'],int(v['k'])//(2 if changed else 1),int(changed),v['digest']])
    save(out/'late.csv','h call arm k changed digest',table,task)
    print(len(table),'arrays',sum(q[4]for q in table),'changed vs regular, 0 vs simultaneous FP16')
if __name__=='__main__':
    task,tag,label=sys.argv[1:];locations(task);test_late(task,tag,label)
