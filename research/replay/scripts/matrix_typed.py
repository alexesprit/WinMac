"""Measure typed input mapping, helper overhead, exact sparse MPP and full MPP."""
from matrix_equal import *
extra=['mpd16','mpt16','mpc16','mpe16']
compare=['mxwin','sgt08','sgb08','mxv08','mpr16','mpw16',*extra]
def span_typed(name):
    return 16 if name in extra else tile(name)
transform_typed=adapt(host_grid,span=span_typed)
def coordinates(task,dest):
    cells=rows(raw/'coords2/locations.csv')
    survey=[]
    for dtype in ('float','half'):
        for role in ['left','right','out']:
            data=[q for q in cells if q['tensor']==role and q['type']==dtype]
            assigned=set();positions=set()
            n=8 if role=='out'else 16
            for q in data:
                lane,t,x,y=[int(q[f])for f in ['lane','slot','x','y']]
                col=4*(lane&1)+(lane&8);row=((lane>>1)&3)+((lane>>2)&4)
                want=(col+t%4+(16*(t//8)if role=='left'else 0),row+8*((t//4)%2 if role=='left'else t//4))
                assert (x,y)==want and 0<=lane<32 and 0<=t<n
                assigned.add((lane,t));positions.add((x,y))
            assert len(assigned)==len(positions)==32*n
            survey.append([dtype,role,len(positions),sha(raw/'coords2/locations.csv')])
    save(dest/'proven.csv','type role checked input',survey,task)
def typed_build(task,tag):
    f=data/tag/'test.metal';l=raw/tag
    if task=='run':
        for p in f.parent,l:p.mkdir(exist_ok=True)
    coordinates(task,l)
    base=data/'eq2/equal.metal'
    assign(task,f,base.read_text()+(src/'matrix_typed_tensor.metal').read_text())
    version(task,tag,'26.2',f,[base,'matrix_reversed.metal','matrix_reuse.metal','matrix_controls.metal',
                                'matrix_hardware.metal','matrix_equal.metal','matrix_typed_tensor.metal'])
    for suffix,s,is_seq in [('ordinary',fixture_host(),False),('stress',fixture_host(True),False),('seq',seq.source(),True)]:
        host(task,tag+suffix,transform_typed(s,compare,is_seq))
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:];locations(task)
    if label=='build':typed_build(task,tag)
    else:
        link(task,tag,label,compare)
        exercise(task,tag,label,rest,compare,transform_typed,compare)
