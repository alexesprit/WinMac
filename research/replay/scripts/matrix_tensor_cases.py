"""Compare masked MPP against the same operation on raw pointers and view helpers."""
from matrix_typed import *
other=['mpa16','mpg16']
panel=compare+other
def span_full(name):
    return 16 if name in other else span_typed(name)
def control(task,tag):
    f=data/tag/'cases.metal';l=raw/tag
    if task=='run':
        for p in f.parent,l:p.mkdir(exist_ok=True)
    coordinates(task,l)
    base=data/'tt1/test.metal'
    assign(task,f,base.read_text()+'''
kernel void mpa16(ABI){typedTensor<false,false,true>(h,r,group,lane);}
kernel void mpg16(ABI){typedTensor<true,true,true>(h,r,group,lane);}
''')
    version(task,tag,'26.2',f,[base,'matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal',
                                'matrix_hardware.metal','matrix_equal.metal','matrix_typed_tensor.metal'])
    for suffix,s,is_seq in [('ordinary',fixture_host(),False),('stress',fixture_host(True),False),('seq',seq.source(),True)]:
        host(task,tag+suffix,full_transform(s,panel,is_seq))
full_transform=adapt(host_grid,span=span_full)
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:];locations(task)
    if label=='build':control(task,tag)
    else:
        link(task,tag,label,panel)
        exercise(task,tag,label,rest,panel,full_transform,panel)
