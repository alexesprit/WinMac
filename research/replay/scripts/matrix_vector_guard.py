"""Device-only guards and a same-width typed texture comparison."""
from matrix_vector_abi import *
guarded=['current','fp16','mxwave','mxquad','mxtex','sgdiag','mpdiag','sgsafe','mpsafe','mxsource','sgoriginal','mporiginal']
def run_guard(task,metal,tag,label,build):
    return check_abi(task,metal,tag,label,build,guarded,'matrix_vector_guard.metal',
        ('matrix_vector_diag.metal','matrix_vector.metal'),
        choose('sweep'if label=='controls'else 'edges'if label=='large'else label,len(guarded)))
if __name__=='__main__':
    task,metal,tag,label,*extra=sys.argv[1:];locations(task)
    run_guard(task,metal,tag,label,bool(extra))
