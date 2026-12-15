"""Preselected extensions below and beyond the 249/250 cases. Reuse all existing sources."""
from bank_ablate import *
import bank_air,bank_lib
counts=[64,224,248,251,264,320,384,512]
directory=logs/'stretch';directory.mkdir(exist_ok=True)
def export(task,func,mod):
    call=FunctionType(func.__code__,dict(vars(mod),primary=counts,logs=directory))
    call(task,counts)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for step in steps:
        if step=='msl':series(task,counts,['base','device'],'extra')
        elif step=='prepare':export(task,create,bank_air)
        elif step=='native':export(task,review,bank_lib)
        elif step=='time':compare(task,4096,counts,'held')
        else:raise ValueError(step)
