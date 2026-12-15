"""Establish the two reachable inner-loop domains in early and late mask paths."""
from coeff_early import *
from collections import Counter
legal=[k for k in targets if k!='long']
def verify_visits(label,n,mode,d):
    log=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in log and 'nonfinite_comparisons=0' in log
    handles=lambda text:{q for q in text.splitlines() if q.startswith('handle ')}
    expect=handles((early.ledger/'lit-shift-1-stock/cpu.log').read_text())
    assert handles(log)==expect and len(expect)==154
    for p in ['typed_inputs.hpp',focus+'.slots',focus+'.ops']:
        assert sha(early.atlas/p)==sha(early.b/p)
    a=prior.check_visits('lit-shift',n,mode,d,early.nested,[488,520,490,516,1124,1342,1344])
    v={int(q['block']):int(q['hits']) for q in prior.records(d/'cpu.csv')}
    count,row,disabled=targets[label]
    levels=[(count if isinstance(count,int) else count[i%len(count)]) if not disabled else 0 for i in range(24)]
    def visits(selection):
        return 4*n*sum(max(z-1,0) for z in selection)
    assert v[494]==96*n and v[495]==96*n*int(not disabled)
    assert v[496]==4*n*sum(z>0 for z in levels)
    assert v[498]==visits(levels),(v[498],visits(levels))
    assert all(v[b]==0 for b in [772,794,811])
    assert v[1134]==visits(levels[12:]),(v[1134],visits(levels[12:]))
    return a+[v[498],v[1134]]
def prepare(label,n,way='audit'):
    val=[]
    for mode in ('stock','both'):
        assert launch(label,n,mode,way)==0
        v=verify_visits(label,n,mode,where_early(label,n,mode))
        val.append(v)
    assert val[0][-4:]==val[1][-4:]
    return val[0]
if __name__=='__main__':
    n=int(sys.argv[2])
    for label in sys.argv[3:] or legal:
        v=prepare(label,n,sys.argv[1])
        print(label,v[2],v[-2:],v[-3][:14],flush=True)
