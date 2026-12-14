"""Offline ablation only. The replay owns distinct, aligned allocations.
Even a syntactically read-only handle could alias a writer in general."""
from passes import *
import re
from collections import Counter
for src in sys.argv[1:]:
    ll=Path(src+'.ll').read_text()
    calls=re.compile(r'^  (?:%[\w.]+ = )?call .*?@air\.(read|write|fence)_texture_buffer_1d[^\n]+?addrspace\(1\)\* (%[\w.]+).*?\n',re.M)
    kinds=Counter(x.groups() for x in calls.finditer(ll))
    write_set={n for k,n in kinds if k=='write'}
    read_set={n for k,n in kinds if k=='read'}
    assert sum(kinds.values())==28 and len(write_set)==1 and len(read_set)==3
    assert all(kinds['read',n]==kinds['fence',n]==4 for n in read_set)
    for mode in ['read','all']:
        def subst(m):
            k,h=m.groups()
            return '' if k=='fence' and (mode=='all' or h not in write_set) else m.group()
        out=calls.sub(subst,ll)
        assert out.count('call void @air.fence_texture_buffer_1d')==(0 if mode=='all' else 4)
        write(src,src+'-'+mode,'verify',out)
