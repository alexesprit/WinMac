"""Direct device reads with and without matrix arithmetic in the same fixture."""
from matrix_sequence import *
from matrix_rates import stats
arms=['sgstep','mpstep','mxalu','mxwave','mxvec','mxpair']
def study_run(task,tag,label,rest):
    locations(task)
    assert sha(src/'matrix_hardware.metal')==json.loads((raw/'v2/build.json').read_text())['inputs']['msl']
    if label=='build':
        build(task,tag,src/'matrix_controls.metal')
    elif label.startswith(('all','stress','pilot','split','timing')):
        check(task,tag,label,keys=['current','fp16','six','msl',*arms])
        if label.startswith('timing'):stats(task,label)
    else:
        execute(task,label,tag,*map(int,rest),keys=['fp16','six','msl','duplicate',*arms])
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:]
    study_run(task,tag,label,rest)
