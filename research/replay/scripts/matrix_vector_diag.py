"""Diagonal scalar-product control for both wave references."""
from matrix_vector_call import *
variants=['current','fp16','mxwave','mxsource','mxpaid','sgdiag','mpdiag','sgtree','mptree']
if __name__=='__main__':
    task,metal,tag,label,*extra=sys.argv[1:];locations(task)
    execute(task,metal,tag,label,bool(extra),variants,sourcefile='matrix_vector_diag.metal',includes=('matrix_vector.metal',))
