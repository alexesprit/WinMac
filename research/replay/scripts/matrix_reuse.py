"""Mask the K dimension in loaded cooperative tiles instead of reloading it."""
from matrix_sequence import *
from matrix_rates import stats
arms=['sgstep','mpstep','sgblock','sghalf','mxblock','mpblock','mphalf']
def reuse(task,tag,label,rest):
    locations(task)
    for base,file in [('v2','hardware'),('c1','controls')]:
        assert sha(src/('matrix_'+file+'.metal'))==json.loads((raw/base/'build.json').read_text())['inputs']['msl']
    if label=='build':
        build(task,tag,src/'matrix_reuse.metal')
    elif label.startswith(('pilot','stress','split','all','timing')):
        check(task,tag,label,keys=['current','fp16','mxvec',*arms])
        if label.startswith('timing'):stats(task,label)
    else:
        execute(task,label,tag,*map(int,rest),keys=['fp16','mxvec','duplicate',*arms])
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:]
    reuse(task,tag,label,rest)
