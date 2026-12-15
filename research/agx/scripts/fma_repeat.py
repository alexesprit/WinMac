"""Check replication after a two-way loop hint using single-site signs."""
from fma_panel import *
from collections import defaultdict
def probes():
    for key in programs:
        ids=range(64) if key=='stock-exact-tile2' else [0,1,2,17,36,63]
        for i in ids:yield key,i
def structural(b):
    # All observed non-unrolled MatMul controls. Keep the string filter separate
    # from the measured sign-bit set. No assumption of globally valid framing.
    for i in range(0,len(b)-11,2):
        block=b[i:i+8]
        if (block[0]&7==1 and block[1]&1==0 and block[2]&7==6 and block[3]&1==0
            and block[4] in [0x01,0x81,0xc1,0x83] and block[6]&~20==0 and block[7]&~21==0):
            yield i+4,('narrow' if block[0]&8==0 else 'wide')
def analyze():
    valid=defaultdict(set)
    totals=Counter()
    with (raw/'fma-replicas.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case site baseline delta changed sparse offsets candidate_types'.split())
        for key,i in probes():
            b=bins(key,'original');d=bins(key,'s%02d'%i)
            candidates=dict(structural(b))
            delta=diffs(b,d)
            ok=len(b)==len(d) and 0<len(delta)<=2 and all(b[k]^d[k]==16 for k in delta)
            if ok:
                assert not valid[key]&set(delta)
                valid[key].update(delta)
            why=len(delta) if ok else 'other'
            totals[key,why]+=1
            w.writerow([key,i,len(b),len(d)-len(b),len(delta),ok,' '.join(map(str,delta[:5])),
                ' '.join(candidates.get(j,'unrecognized') for j in delta) if ok else ''])
    with (raw/'fma-layouts.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case narrow wide known markers_found other_candidates one two shifted'.split())
        for key in programs:
            b=bins(key,'original');candidates=dict(structural(b))
            truth=valid[key]
            if 'tile2' not in key:
                all_body=bins(key,'all')
                ix=set(diffs(b,all_body))
                assert len(ix)==64 and len(all_body)==len(b) and all(b[j]^all_body[j]==16 for j in ix) and truth<=ix
                truth=ix
            hit=set(candidates)&truth
            stats=Counter(candidates.values())
            row=[key,stats['narrow'],stats['wide'],len(truth),len(hit),len(candidates)-len(hit),totals[key,1],totals[key,2],totals[key,'other']]
            print(*row)
            w.writerow(row)
if __name__=='__main__':
    for key,i in probes():
        if 'build' in sys.argv:build_one(key,'s%02d'%i,[i])
        if 'archive' in sys.argv:archive_one(key,'s%02d'%i)
    if 'check' in sys.argv:analyze()
