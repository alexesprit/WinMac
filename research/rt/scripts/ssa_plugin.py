"""Read one live graph, emit a bounded list of conditional research edits.
The caller separately accepts stable, disjoint inputs and reconvergence assumptions.
"""
from ssa_guard import *
def plans(g):
    used=set()
    for k in g.orsites():
        why,v=decision(g,k)
        if not v:continue
        keys='duplicate union broadcast source remaining guard bit clear last'.split()
        ar=[v[q] for q in keys]
        require(all(x[0]=='v' and x[1:].isdigit() for x in ar),'unexpected values')
        writes=set(ar[:3]+ar[5:])
        require(len(writes)==7 and not writes&used,'overlapping edits')
        used|=writes
        yield tuple(int(i[1:]) for i in ar)
def select(text):
    try:
        g=GraphSSA(code=text)
        return list(plans(g))
    except (Refusal,KeyError,IndexError,ValueError,TypeError,AssertionError,RecursionError):
        return []
if __name__=='__main__':
    for row in select(sys.stdin.read()):print(*row)
