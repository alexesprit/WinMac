"""Compare 32-thread groups with exactly the same two output coordinates per lane."""
from matrix_grid import *
typed=['mxd08','mxf08','mxs08','mxu08','mxt08','mxb08','mxv08','mxj08','sgt08','sgb08']
equiv=['mxwin','sgr08','sgw08','mpr16','mpw16','sgblock',*typed]
def tile(name):
    return 8 if name in typed else span(name)
transform=adapt(host_grid,span=tile)
def generate(task,tag):
    f=data/tag/'equal.metal'
    if task=='run':f.parent.mkdir(exist_ok=True)
    # Keep the previous study's type decoding and view format implementations.
    library=replay/'matrix.metal'
    t=library.read_text().split('template<uint T,bool scalar>')[0]
    t=once(t,'struct Root { uint words[8]; device const uint *types; };','')
    assign(task,f,source_grid()+'\n'+t+'\n'+(src/'matrix_equal.metal').read_text())
    version(task,tag,'26.2',f,['matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal',
                                'matrix_hardware.metal','matrix_equal.metal',library])
    for suffix,s,is_seq in [('ordinary',fixture_host(),False),('stress',fixture_host(True),False),('seq',seq.source(),True)]:
        host(task,tag+suffix,transform(s,equiv,is_seq))
    table=[]
    for h,m,k,n,z in sorted(workload(task)[0]):
        seen=set();pixels=set();edge=32 if h else 64
        for gx in range((m+edge-1)//edge*(edge//8)):
            for gy in range((n+edge-1)//edge*(edge//8)):
                if 8*gx>=m or 8*gy>=n:continue
                for lane in range(32):
                    x=2*(lane&1)+((lane>>1)&4)
                    y=((lane>>1)&3)+((lane>>2)&4)
                    i=8*gx+y;j=8*gy+x
                    if i>=m:continue
                    for v in (0,1):
                        if j+v<n:
                            assert (i,j+v)not in seen
                            seen.add((i,j+v))
                    if n==3 or j&2:continue
                    assert j+3<n and (i,j//4)not in pixels
                    assert (lane^1)==lane+1
                    pixels.add((i,j//4))
        assert len(seen)==n*m and len(pixels)*4==(0 if n==3 else m*n)
        table.append([h,m,k,n,len(seen),len(pixels)])
    save(raw/tag/'pixels.csv','h m k n unique rgba',table,task)
def link(task,tag,label,methods):
    if task!='run':return
    dest=data/label;dest.mkdir(exist_ok=True)
    src0=data/tag/'shader.metallib'
    for h in range(3):
        for name in methods:
            if name.startswith(('mx','mp','sg')):
                p=dest/f'h{h}-{name}.metallib'
                if not p.exists():os.link(src0,p)
                assert sha(src0)==sha(p)
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:]
    locations(task)
    if label=='build':generate(task,tag)
    else:
        link(task,tag,label,equiv)
        exercise(task,tag,label,rest,equiv,transform,equiv)
