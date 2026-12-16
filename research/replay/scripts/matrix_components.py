"""Do shared four-channel reads and complete output writes change the result?"""
from matrix_tensor_cases import *
compact=['mxo08','mxn08','sgo08','sgn08']
wide=['mxwide','mxpack','sgwide','sgpack']
samples=['mxwin','mxv08','sgt08','sgb08','sgw08','mpe16',*compact,*wide]
def footprint(name):
    return 8 if name in compact+wide else span_full(name)
def wide_grid(text,variants,sched):
    a=adapt(host_grid,span=footprint)(text,variants,sched)
    fn='static int factorY(int v,int h){return scaleFor(v,h)/('+'||'.join(f'!strcmp(names[v],"{x}")'for x in wide)+'?2:1);}\n'
    a=once(a,'static MTLSize shapeFor(int v,int h) {',fn+'static MTLSize shapeFor(int v,int h) {')
    if sched:return once(a,'MTLSizeMake(u,u*y,1)','MTLSizeMake(u,factorY(v,h)*y,1)')
    return once(a,'gx*=u;gy*=u;','gx*=u;gy*=factorY(v,h);')
def check_lanes(task,l):
    ax=lambda lane:2*(lane&1)+((lane>>1)&4)
    ay=lambda lane:((lane>>1)&3)+((lane>>2)&4)
    table=[]
    for lane in range(32):
        for p in range(0,8,2):
            left=(lane&~9)+((p&2)>>1)+((p&4)<<1)
            right=(lane&9)+((p&2)<<1)+((p&4)<<2)
            assert ax(left)==p and ay(left)==ay(lane)
            assert ax(right)==ax(right+2)==ax(lane)
            assert (ay(right),ay(right+2))==(p,p+1)
            assert (ax(lane^1),ay(lane^1))==(ax(lane)^2,ay(lane))
            table.append([lane,p,left,right,right+2,2*p])
    save(l/'map.csv','lane pair a b0 b1 k_start',table,task)
    test=[]
    for h,m,k,n,s in sorted(workload(task)[0]):
        t=32 if h else 64
        for w in (8,16):
            hit=set();count=0
            for i in range(0,((m+t-1)//t)*t,8):
                for j in range(0,((n+t-1)//t)*t,w):
                    count+=1
                    if i>=m or j>=n:continue
                    for lane in range(32):
                        for col in range(w//4):
                            p=(i+ay(lane),j+ax(lane)*(w//8)+col)
                            if p[0]<m and p[1]<n:
                                assert p not in hit
                                hit.add(p)
            assert len(hit)==m*n and k%16==0 and n in (3,32,128)
            test.append([h,m,k,n,w,count,len(hit)])
    save(l/'coverage.csv','h m k n span groups cells',test,task)
def component_build(task,tag):
    f=data/tag/'vectorized.metal';l=raw/tag
    if task=='run':
        for p in f.parent,l:p.mkdir(exist_ok=True)
    check_lanes(task,l)
    base=data/'tt2/cases.metal'
    assign(task,f,base.read_text()+(src/'matrix_components.metal').read_text())
    version(task,tag,'26.2',f,[base,'matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal',
                                'matrix_hardware.metal','matrix_components.metal'])
    for suffix,s,is_seq in [('ordinary',fixture_host(),False),('stress',fixture_host(True),False),('seq',seq.source(),True)]:
        host(task,tag+suffix,wide_grid(s,samples,is_seq))
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:];locations(task)
    if label=='build':component_build(task,tag)
    else:
        link(task,tag,label,samples)
        exercise(task,tag,label,rest,samples,wide_grid,samples)
