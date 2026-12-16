"""Compare two-term SIMD instructions, matching controls and existing libraries."""
from matrix_version import version
from matrix_sequence import *
from matrix_rates import stats
from matrix_fused import examine
from types import FunctionType
arms=['mxwin','mxrdna','sgnormal','sgrev','sgxor','sgfinite','sghalf','sgblock','mp16','mpstep']
def paired(task,tag,label,rest):
    locations(task)
    if label=='build':
        version(task,tag,'26.2','matrix_reversed.metal',['matrix_reuse.metal','matrix_controls.metal','matrix_hardware.metal'])
    elif label.startswith(('pilot','stress','all','timing','split')):
        keys=['current','fp16',*arms]
        def inputs0(x):
            inputs,kw=cases(x)
            if x.startswith('timing'):kw.update(trials=len(keys))
            return inputs,kw
        panel=FunctionType(setup.__code__,dict(setup.__globals__,cases=inputs0),argdefs=setup.__defaults__)
        assess=FunctionType(check.__code__,dict(check.__globals__,setup=panel))
        assess(task,tag,label,keys)
        examine(task,'fused1',label)
        if label.startswith('timing'):stats(task,label)
    else:
        execute(task,label,tag,*map(int,rest),keys=['fp16','duplicate',*arms])
if __name__=='__main__':
    task,tag,label,*rest=sys.argv[1:];paired(task,tag,label,rest)
