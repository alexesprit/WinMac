"""Lighting cohorts for additional ABI variants. All runs use the private PR71 build."""
from slot_run import *
def suite(mode,count=88,base='msc'):
    fwd=[];rev=[]
    for key in lighting:
        label=key+'-'+mode
        ref=key+'-'+base
        suffix='empty' if key=='nohair' else 'full multi scattered center corner edge'
        r='empty' if key=='nohair' else 'multi full'
        fwd.append(f'{label}-first {ref} {label} {count} {suffix}')
        rev.append(f'{label}-second {label} {ref} {count} {r}')
    return {mode+'-first':fwd,mode+'-second':rev[::-1]}
def execute(task,mode,base,count):
    jobs=suite(mode,int(count),base)
    for key in jobs:run_panel(task,key,jobs)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    if task=='run':guard=exclusive()
    execute(task,*steps)
