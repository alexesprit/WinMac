"""Check byte separability by descriptor across both compilers and signatures.
Predict ii from ff, if and fi. Separability does not identify instructions.
"""
from mix_compile import *
def predict(a,b,c,d):
    if len({len(x)for x in (a,b,c,d)})!=1:return [-1]*7
    x={i for i,(m,n) in enumerate(zip(a,b)) if m!=n}
    y={i for i,(m,n) in enumerate(zip(a,c)) if m!=n}
    dst=bytearray(a)
    for i in x:dst[i]=b[i]
    for i in y:dst[i]=c[i]
    diff=sum(q!=s for q,s in zip(d,dst))
    # At a moved region, independent alignment or scheduling can cause a large
    # byte-position delta. Compare the multiset of all 16-byte windows too.
    def cells(s):return Counter(s[i:i+16] for i in range(len(s)-15))
    windows=cells(a)
    return [len(x),len(y),len(x&y),diff,len(windows),
            sum((windows-cells(b)).values()),sum((windows-cells(c)).values())]
def compare(task,h):
    data=[]
    for stage in compilers:
        for diag,fn in enumerate([member,diagnostic]):
            libs=[fn(h,stage,b)for b in range(4)]
            parts=[pg.sections(q) for q in libs]
            for field in ('main','prefix','__GPU_METADATA','relocs'):
                blobs=[t[field] for t in parts]
                if field=='relocs':blobs=[repr(b).encode()for b in blobs]
                def classes(keys):
                    m={}
                    return ''.join(str(m.setdefault(v,len(m))) for v in keys)
                vector=classes(blobs)
                stats=predict(*blobs)
                print(h[:4],stage,diag,field,vector,stats,flush=True)
                data.append([stage,diag,field,vector,len(set(blobs)),*map(len,blobs),*stats,
                             *[hashlib.sha256(x).hexdigest()for x in blobs]])
    write(rawmix/(h+'-components.csv'),'stage diagnostic component pattern distinct ff if fi ii changed_list changed_extra overlap wrong unique16 missing_list16 missing_extra16 hash_ff hash_if hash_fi hash_ii',data,task)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    for h in subset(ids):compare(task,h)
