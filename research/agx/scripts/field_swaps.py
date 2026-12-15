"""Only execute field changes that exactly reproduce an emitted synthetic body."""
from fma_fields import *
from collections import defaultdict
fields={
    ('f',16):{'x':{71:2,73:240},'y':{78:128,79:255},'z':{82:254},'neg_product':{72:32},'neg_add':{85:64}},
    ('h',4):{'x':{95:255},'explicit':{97:255},'implicit_role':{96:1}},
    ('h',6):{'x':{95:255},'y':{97:255},'z':{99:255}},
    ('h',8):{'x':{95:255},'y':{97:255},'z':{99:255},'neg_product':{101:8},'neg_add':{98:16}}
}
def swap(x,y,expected,tag,changeset,key='whole'):
    b=raw(x);t=raw(y)
    pred=bytearray(b)
    for i,mask in changeset.items():pred[i]=(t[i]&mask)|(b[i]&~mask)
    assert bytes(pred)==t and b!=t and len(t)==len(b)
    arc=(out/(x+'.archive')).read_bytes();assert arc.count(b)==1
    path=out/(x+'-via-'+tag+'-'+y+'.archive')
    path.write_bytes(arc.replace(b,pred))
    got=check(x,path,key,expected,'load',path.with_suffix('.out'))
    return got
def main():
    data={n:f for test in (False,True) for n,_,f in cases(test)}
    groups=defaultdict(list)
    for n in data:
        try:
            *p,w=decode(n,raw(n))
            if tuple(p)==truth(n):groups[n[:-4],w].append(n)
        except (ValueError,IndexError):continue
    tally=defaultdict(int)
    with (base/'raw/fma-swaps.csv').open('w',buffering=1) as fp:
        log=csv.writer(fp)
        log.writerow('source target layout bytes field edits output_sha'.split())
        for (prefix,width),items in groups.items():
            for x,y,diff in pairs(items):
                for field,mask in fields[prefix[0],width].items():
                    if not all((l^r)&~mask.get(i,0)==0 for i,l,r in diff):continue
                    if tally[prefix,width,field]>=3:continue
                    if outputs(data[x],datasets['whole'])==outputs(data[y],datasets['whole']):continue
                    got=swap(x,y,data[y],field,mask)
                    assert got==hashlib.sha256((out/(y+'.whole.out')).read_bytes()).hexdigest()
                    tally[prefix,width,field]+=1
                    edits=' '.join(f'{i}:{l:02x}>{r:02x}' for i,l,r in diff)
                    log.writerow([x,y,prefix,width,field,edits,got])
    print('swaps',sum(tally.values()))
    for k,v in sorted(tally.items()):print(*k,v)
if __name__=='__main__':main()
