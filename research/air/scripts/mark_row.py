"""Diagnostic changes to 8c99 row addresses. Never load in a working runtime."""
from row_plan import *
import row_case as rc, distance
rootmark=work/'mark'
logmark=raw/'mark'
for p in [rootmark,logmark]:p.mkdir(exist_ok=True)
def path(which,tag):
    if tag in ('control','wide'):return rc.destination(which,tag)
    return rootmark/(which+'-'+tag+'.metallib')
gen=FunctionType(rc.generate.__code__,dict(vars(rc),destination=path))
native=FunctionType(rc.capture.__code__,dict(vars(rc),destination=path,notes=logmark))
patterns={'p':(4,4,4,4,0),'q':(0,0,0,0,4),'m':(-1,-1,-1,-1,0),
          'u':(1,1,1,1,0),'f':(0,0,0,4,0),'x':(0,0,0,0,-4)}
bases=(397,398,399,400,420)
markers=[f'{k}{i}' for k in 'pq' for i in range(5)]
class Shift:
    def __init__(self,text):
        self.plan=Plan(text)
        self.blocks=[]
        for s in self.plan.plans:
            l=s['l'];g=self.plan.g
            offsets=[k for k in l if g.s[k].startswith(f'add i32 {l[1]}, ')]
            assert len(offsets)==5
            d={int(g.s[k].split()[-1])//4:self.plan.offset[k] for k in offsets}
            assert sorted(d)==list(bases)
            self.blocks.append(d)
    def __call__(self,tag):
        lines=self.plan.src.copy()
        edits=patterns[tag[0]]
        for c in tag[1:]:
            d=self.blocks[int(c)]
            for start,delta in zip(bases,edits):
                if not delta:continue
                line=lines[d[start]]
                assert line.endswith(', '+str(start*4))
                lines[d[start]]=line.rsplit(' ',1)[0]+' '+str((start+delta)*4)
        assert sum(x!=y for x,y in zip(lines,self.plan.src))==sum(bool(d) for d in edits)*(len(tag)-1)
        return '\n'.join(lines)+'\n'
def table_of(task,action,which,group,tags):
    if action=='build':
        original=sources[which].with_suffix('.ll').read_text()
        rec=gen(task,which,tags,Shift(original))
        fields='which variant source text library br phi load shl lshr select gep'
    else:
        assert action=='native'
        rec=native(task,which,tags)
        fields='which variant library archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj same_main same_prefix'
    save(logmark/(which+'-'+group+'-'+action+'.csv'),fields,rec,task)
def program(which,tag):
    return ac.u.info(ac.u.native_path(path(which,tag)).with_suffix('.obj'))
def spans(b):
    return [(end,pc) for pc,end in distance.offsets(b) if end<pc]
def sites(b,left,right):
    return [(i,b[i:i+8]) for i in range(left,right,2) if b[i]&15==15 and b[i+2]&63==3]
def locate(b):
    out={}
    for i,(left,right) in enumerate(spans(b)):
        q=sites(b,left,right)
        if [z[4] for _,z in q]==[120,24]*3+[120,0]:out[i]=q
    return out
if __name__=='__main__':
    task,which,action=sys.argv[1:]
    table_of(task,action,which,'markers',markers)
