"""Check and vary synchronization in two specific one-wave MatMul replays.
All edits apply to ignored AIR copies. See phase_ir.py for the address and path checks.
"""
from shape_sync import text,work,root,run,diag,audit,write
from pathlib import Path
import csv,re,sys
from tile import blocks,classify,select
from demand import Graph
from collections import Counter
from functools import lru_cache
raw=root/'air/raw'
sync='  call void @air.wg.barrier(i32 2, i32 1)'
def plan(s):
    assert s.count(sync)==9 and s.count('call void @air.wg.barrier')==9
    (head,lines,at,branch),=blocks(s)
    assert lines.count(sync)==1 and lines[-1].endswith('label '+head)
    action,desc=classify(head,[l for l in lines if l!=sync],at,branch)
    assert action=='eligible' and desc['trips']==4 and desc['loads']==32
    label,=re.findall(r'^([0-9]+):[^\n]*\n  br label '+head+r'\n',s,re.M)
    assert f'{head[1:]}:' in s and s.index('  br label '+head)<s.rindex(sync)
    return head,'%'+label,lines

def ablate(s,mode):
    head,pre,body=plan(s)
    k=-1
    def keep(m):
        nonlocal k
        k+=1
        if k==0:return m[0]
        if k==8:return '' if mode in ['move','both'] else m[0]
        return '' if mode in ['join','both'] else m[0]
    changed=re.sub(re.escape(sync)+'\n',keep,s)
    if mode in ['move','both']:
        br='  br label '+head+'\n'
        assert changed.count(br)==1
        changed=changed.replace(br,sync+'\n'+br)
    assert changed.count(sync)==(2 if mode in ['both','join'] else 9)
    return changed

def compile_variants():
    from phase_ir import inspect
    for h in [1,2]:
        s=text(h,'srv')
        inspect(h,s)
        for mode in ['join','move','both']:
            edited=ablate(s,mode)
            src=str(work/f'h{h}-srv');dst=str(work/f'h{h}-{mode}')
            write(src,dst,'verify',edited)
            if mode=='both':
                for count in [2,4]:
                    loop,_,desc=select(edited,count)
                    assert desc and desc['trips']==4 and loop!=edited
                    write(src,dst+str(count),'verify',loop)
def tests(label):
    reverse=label.endswith('rev')
    cases=diag()[1:]+[(h,m,32,3 if h==1 else 32,0) for m in [10,115,151] for h in [1,2]]
    variants=['current','srv','join','move','both','both2','both4','msl']
    run(label,variants,cases[::-1] if reverse else cases,11,48,modes=(0,1,5),chains=(1,3),split=reverse,reverse=reverse)
    audit(label)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':compile_variants()
        elif arg in ['phase','phase-rev']:tests(arg)
        else:raise ValueError(arg)
