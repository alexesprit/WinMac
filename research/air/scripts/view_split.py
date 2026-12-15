"""Isolate read-only and write-only branch effects on a matched four-way panel."""
from view_device import *
def split(task,h,stage,case):
    pool={tag:file(h,stage,tag) for tag in ['clean','read','write','all']}
    pairs=[('clean','read','read'),('clean','write','write'),('read','all','plus-write'),
           ('write','all','plus-read'),('clean','all','both')]
    cohort(task,h,case,pool,'split-'+stage,pairs)
if __name__=='__main__':
    task,subset,*labels=sys.argv[1:];assert task in ('run','audit') and labels
    if task=='run':guard0=lock()
    for h in target_set(subset):
        guard('audit',h)
        for stage in compilers:
            for case in labels:split(task,h,stage,case)
