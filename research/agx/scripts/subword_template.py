"""Derive conservative contexts on the pressure controls, keeping slot bits free."""
from subword_check import *
from functools import lru_cache
positions={'w4':SW,'w8':HWRITE,'r4':SR,'r8':HREAD}
training=tuple(sorted(set(calibration)|set(families['fresh'])|set(families['prior'])))
def expanded(x):
    # Exclude slot bit 8 from the comparison (bit 49 of the long read).
    hits=[v for v in broad(x) if v[1]!='r8']
    for i in range(0,len(x)-7,2):
        z=x[i:i+8]
        if z[0]&7!=4 or z[2]&0xbf!=33:continue
        key,slot=splitbits(z,HREAD)
        t=bytes.fromhex(key)
        if t[5]>=8 or t[6]!=(160|(t[5]&1)|((t[5]&6)<<1)):continue
        hits.append((i,'r8',key,slot))
    return sorted(hits)
def freeze(mode):
    for label in ('prior','fresh'):observations(mode,label,expanded,'second')
    assert all(evaluate(c,expanded)[-1] for c in training)
    # Require actual observed operand contexts in training. No masking beyond
    # the independently located slot bits when testing an arbitrary binary.
    seen=Counter()
    examples={}
    for c in training:
        x=data(c)
        for i,t,k,v in expanded(x):
            seen[t,k]+=1
            examples.setdefault((t,k),(c,i,v))
    save(sub/'contexts.csv','form context occurrences count offset slot',
        [[t,k,seen[t,k],*examples[t,k]] for t,k in sorted(seen)],mode)
    print(len(training),len(seen),sum(seen.values()),Counter(t for t,k in seen))
@lru_cache(None)
def contexts():
    result={k:set() for k in positions}
    for q in rows(sub/'contexts.csv'):result[q['form']].add(q['context'])
    return result
def strict(x):
    return [q for q in expanded(x) if q[2] in contexts()[q[1]]]
if __name__=='__main__':freeze(sys.argv[1])
