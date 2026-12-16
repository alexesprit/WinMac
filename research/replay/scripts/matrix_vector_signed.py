"""Correct the second-segment negative-zero case and time the host contract."""
from matrix_vector_stress import stress
from matrix_vector_schedule import *
singles=['current','fp16','mxwave','mxquad','mxtex','sgsafe','mpsafe','sgfix','mpfix']
timed=['fp16','duplicate','mxtex','mxquad','sgsafe','mpsafe','sgfix','mpfix']
def signed(task,metal,tag,label,build):
    msl='matrix_vector_signed.metal'
    inc=('matrix_vector_guard.metal','matrix_vector_diag.metal','matrix_vector.metal')
    if label in ('stress','batch'):
        lib=version(task,metal,'26.2',msl,inc)[0]/'shader.metallib'
        if label=='stress':return stress(task,metal,tag,build,singles,lib)
        return schedule(task,tag,128,0,0,-1,3,build,timed,metal=lib)
    return check_abi(task,metal,tag,label,build,singles,msl,inc)
if __name__=='__main__':
    task,metal,tag,label,*extra=sys.argv[1:];locations(task)
    signed(task,metal,tag,label,bool(extra))
