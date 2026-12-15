"""Same four-library replay, giving the pipeline the original plus exactly one extra pass."""
from corpus_budget import *
import expand_device as ed
def panel(task,label,case):
    choice=[h for h,k in targets(label) if h in lp.targets and k=='stock']
    base=scope/label;ledger=extra/label
    for p in (base,ledger):p.mkdir(exist_ok=True)
    def locate(h,arm,key):
        tag='baseline' if key=='orig' else '500'
        group=rows(extra/(label+'-native.csv'))
        src,=[r for r in group if (r['hash'],r['arm'],r['budget'])==(h,arm,tag)]
        p=candidate(h,arm,src['provider'])
        assert sha(p)==src['lib'] and sha(Path(str(p)+'.archive'))==src['archive']
        return p
    env=dict(vars(ed),targets=choice,file=locate,area=base,log=ledger)
    run=FunctionType(ed.panel.__code__,env)
    run(task,'early',case)
if __name__=='__main__':
    task,label,*cases=sys.argv[1:];assert task in ('run','audit')
    for case in cases:panel(task,label,case)
