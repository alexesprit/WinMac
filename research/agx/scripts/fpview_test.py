from fpview import regions
from field_swaps import *
from collections import Counter

def verify():
    counts=Counter()
    groups=defaultdict(list)
    with (base/'raw/fpview.csv').open('w') as f:
        log=csv.writer(f);log.writerow('case layout offset length mul1 mul2 addend negate prep'.split())
        for test in (False,True):
            for n,_,fn in cases(test):
                match,=regions(raw(n))
                assert match.expr()==truth(n) and match.form==n[:-4]
                counts[match.form,match.length]+=1
                log.writerow([n,match.form,match.offset,match.length,*match.terms,match.signs,match.prep])
                if match.form=='hs' and match.offset<94:groups[match.offset,match.length].append(n)
    print('forms',counts)
    unrelated={l.split()[0] for f in ('corpus','heldout') for l in (base/f'raw/{f}.log').read_text().splitlines()}
    found=[n for n in sorted(unrelated) if list(regions((a/'corpus'/(n+'.bin')).read_bytes()))]
    print('old cases',found)
    return groups
def extra(groups):
    expected={n:fn for n,_,fn in cases(True)}
    counts=Counter()
    with (base/'raw/fpview-swaps.csv').open('w',buffering=1) as fp:
        log=csv.writer(fp);log.writerow('source target offset bytes field edits output_sha'.split())
        for (start,width),items in groups.items():
            masks={k:{i+start-94:m for i,m in fields['h',width][k].items()} for k in fields['h',width]}
            masks['first_conversion']={71:2,73:240}
            if start>82:masks['second_conversion']={83:2}
            for x,y,d in pairs(items):
                for name,mask in masks.items():
                    if counts[width,name]>=3 or not all((l^r)&~mask.get(i,0)==0 for i,l,r in d):continue
                    if outputs(expected[x],datasets['dyadic'])==outputs(expected[y],datasets['dyadic']):continue
                    got=swap(x,y,expected[y],name,mask,'dyadic')
                    assert got==hashlib.sha256((out/(y+'.dyadic.out')).read_bytes()).hexdigest()
                    counts[width,name]+=1
                    log.writerow([x,y,start,width,name,' '.join(f'{i}:{l:02x}>{r:02x}' for i,l,r in d),got])
    print('extra',sum(counts.values()),counts)
if __name__=='__main__':
    groups=verify()
    if '--swap' in sys.argv:extra(groups)
