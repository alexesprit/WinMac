"""Change only the tile span, actual grid multiplier and group dimensions.
This needs a separate launch decision, not a shader-only runtime substitution.
"""
from matrix_reversed import *
from matrix_weight import weights
import matrix_sequence as seq
normal=['mxwin','sgrev','sgblock','mp16','mpstep']
cut=['mxr16','sgr16','sgw16','mpr16','mpw16','sgr08','sgw08','mxh16','mxr08']
methods=normal+cut
def source_grid():
    text='#include "'+str(src/'matrix_reversed.metal')+'"\n'
    def change(file,start,end):
        t=(src/f'matrix_{file}.metal').read_text()
        b=t.index(start)
        return t[b:t.index(end,b)]
    split=[('reversed','template<int order>','\n#define ORDER','reversed'),
           ('reversed','template<bool source>','\nkernel void mxrdna','registerBlock'),
           ('reuse','template<typename T,bool shuffle>','\nkernel void sgblock','block8'),
           ('hardware','template<int Tile,bool faithful,typename T>','\nkernel void mp16','tensorTile')]
    for source,start,end,name in split:
        part=change(source,start,end)
        part=once(part,'template<','template<uint Span,')
        part=once(part,'count==8?64:32','Span')
        part=once(part,'inline void '+name+'(','inline void grid_'+name+'(')
        text+=part+'\n'
    mapping=dict(sgr='reversed<@,1>',sgw='block8<@,float,false>',mxr='registerBlock<@,false>',
                 mxh='registerBlock<@,true>',mpr='tensorTile<@,16,false,half>',mpw='tensorTile<@,16,true,float>')
    for label in cut:
        span=int(label[-2:])
        op=mapping[label[:3]].replace('@',str(span))
        args='q,group,sg,count'+(''if label.startswith('mp')else ',lane')
        text+='kernel void '+label+'(ABI){ Matrix q=bound(h,r);'
        text+=f'if({span}*group.x>=q.m||{span}*group.y>=q.n)return;grid_{op}({args});}}\n'
    return text
def span(label):
    return int(label[-2:])if label in cut else 0
def host_grid(text,variants,seq_mode):
    # A launch table knows only the original program and replacement plan.
    # It must not read any matrix dimensions or synchronize with the GPU.
    helpers='''static int scaleFor(int v,int h) {
    int edge=h?32:64;
    int span=0;
'''+''.join(f'    if(!strcmp(names[v],"{x}"))span={span(x)};\n'for x in variants if span(x))+'''
    return span?edge/span:1;
}
static MTLSize shapeFor(int v,int h) {
    int edge=h?32:64;
    int span=edge/scaleFor(v,h);
    if(span==edge)return MTLSizeMake(h?8:16,h?8:16,1);
    return MTLSizeMake(8,4,1);
}
'''
    text=once(text,'static void load(int h, int v) {',helpers+'static void load(int h, int v) {')
    text=once(text,'    int t = h ? 8 : 16;\n    d.computeFunction=f;\n    d.requiredThreadsPerThreadgroup=MTLSizeMake(t,t,1);\n    d.maxTotalThreadsPerThreadgroup=t*t;',
'''    MTLSize s=shapeFor(v,h);
    d.computeFunction=f;
    d.requiredThreadsPerThreadgroup=s;
    d.maxTotalThreadsPerThreadgroup=s.width*s.height;''')
    if seq_mode:
        return once(text,'[e dispatchThreadgroups:MTLSizeMake(1,y,1) threadsPerThreadgroup:MTLSizeMake(w,w,1)];',
        'int u=scaleFor(v,h); [e dispatchThreadgroups:MTLSizeMake(u,u*y,1) threadsPerThreadgroup:shapeFor(v,h)];')
    return once(text,'    for (int i = 0; i < reps; i++) {',
'''    int u=scaleFor(v,h);
    MTLSize sz=shapeFor(v,h);
    gx*=u;gy*=u;
    tx=sz.width;ty=sz.height;
    for (int i = 0; i < reps; i++) {''')
def map_groups(task,tag,variants):
    cases0=sorted(workload(task)[0]);table=[]
    for h,m,k,n,z in cases0:
        edge=32 if h else 64
        ox=(m+edge-1)//edge;oy=(n+edge-1)//edge
        for v in variants:
            w=span(v)or edge
            assert edge%w==0
            tx=8 if w<edge or h else 16
            ty=4 if w<edge else tx
            count=tx*ty//32
            x=ox*(edge//w);y=oy*(edge//w);seen=set();occupied=0
            for gx in range(x):
                for gy in range(y):
                    a,b=gx*w,gy*w
                    if a>=m or b>=n:continue
                    occupied+=1
                    if v.startswith('mx'):
                        for lane in range(count*32):
                            i=a+(lane if n==3 else 4*(lane//(w//4)))
                            j=b+(0 if n==3 else 4*(lane%(w//4)))
                            if i>=min(m,a+w) or j>=n:continue
                            for r in range(i,min(i+(1 if n==3 else 4),m)):
                                for c in range(j,min(j+4,n)):
                                    assert (r,c) not in seen;seen.add((r,c))
                    else:
                        size=16 if v.startswith('mp')else 8
                        across=(min(n-b,w)+size-1)//size
                        tiles=((min(m-a,w)+size-1)//size)*across
                        for sg in range(count):
                            for j in range(sg,tiles,count):
                                y0=a+size*(j//across);x0=b+size*(j%across)
                                for r in range(y0,min(y0+size,m)):
                                    for c in range(x0,min(x0+size,n)):
                                        assert (r,c) not in seen;seen.add((r,c))
            assert len(seen)==m*n
            table.append([h,m,k,n,v,ox,oy,tx,ty,x,y,occupied,x*y-occupied,m*n])
    save(raw/tag/'grids.csv','h m k n label ox oy tx ty gx gy occupied empty proved',table,task)
    print(len(table),'plans, output words checked',sum(t[-1]for t in table))
def grid_build(task,tag):
    f=data/tag/'grid.metal'
    if task=='run':f.parent.mkdir(exist_ok=True)
    assign(task,f,source_grid())
    version(task,tag,'26.2',f,['matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal','matrix_hardware.metal'])
    for name,s,is_seq in [('ordinary',fixture_host(),False),('stress',fixture_host(True),False),('seq',seq.source(),True)]:
        host(task,tag+name,host_grid(s,cut,is_seq))
    map_groups(task,tag,methods)
def adapt(f,**kwargs):
    return FunctionType(f.__code__,dict(f.__globals__,**kwargs),argdefs=f.__defaults__)
def exercise(task,tag,label,rest,variants=methods,transform=host_grid,cuts=cut,access=lib):
    if label.startswith(('pilot','stress','all','timing','split')):
        keys=['current','fp16',*variants]
        def inputs0(x):
            q,kw=cases(x)
            if x.startswith('timing'):kw.update(trials=len(keys))
            return q,kw
        def get_runner(op,version_id,text):
            return host(op,tag+('stress'if version_id=='midpoint'else 'ordinary'),transform(text,cuts,False))
        panel=adapt(setup,cases=inputs0,host=get_runner,lib=access)
        assess=adapt(check,setup=panel)
        assess(task,tag,label,keys)
        examine(task,'fused1',label)
        if label.startswith('timing'):
            stats(task,label);weights(task,label)
    else:
        run=adapt(execute,source=lambda:transform(seq.source(),cuts,True),lib=access)
        run(task,label,tag,*map(int,rest),keys=['fp16','duplicate',*variants],driver=tag+'seq')
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:];locations(task)
    if label=='build':grid_build(task,tag)
    else:exercise(task,tag,label,rest)
