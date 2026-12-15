"""Compare all saved native loop regions and same-route repeats."""
from volume_family import *
from collections import defaultdict
def check(mode):
    summary=[];seen=defaultdict(set);sig=defaultdict(set)
    tags=[(r/'order1-vol-776d-0-msc-test-0')]
    for path in ('grid','panels','depth'):
        tags.extend(sorted({r/q['tag'] for q in f.read(r/(path+'.csv'))}))
    for p in tags:
        meta=json.loads((p/'meta.json').read_text())
        for k in meta.get('kinds',meta.get('order')):
            if k.endswith('-slot-voxel'):continue
            h=meta['hash'];route,_,v=k.partition('-')
            path=d/p.name/(k+'.metallib.archive.bin')
            code=path.read_bytes()
            pcs=[q.pc for q in stores(code) if q.dim=='3']
            spans=sorted((l,j) for j,l in offsets(code) if j>l and any(l<=q<j for q in pcs))
            inner=[(l,j) for l,j in spans if not any(l<i<=t<j for i,t in spans)]
            counts=[sum(l<=q<j for q in pcs) for l,j in inner]
            copies=[int(t) or 4 for t in (v.removeprefix('vol') or '00')]
            assert counts==[2*t for t in copies] and sum(counts)==len(pcs)
            name=(h,route,k.removesuffix('-vol00'))
            seen[name].add(f.sha(path))
            sizes=[j-l for l,j in inner]
            for i,n in enumerate(copies):sig[i,n].add(sizes[i])
            summary.append([p.name,h[:4],k,len(code),len(pcs),*counts,*sizes,f.sha(path)])
    assert all(len(s)==1 for s in seen.values())
    f.store_table(r/'loops.csv','tag h build bytes sites early late early_bytes late_bytes sha',summary,mode)
    print(len(tags),'panels',len(summary),'bodies',len(seen),'program-route-shape combinations')
    print(dict(sig))
if __name__=='__main__':check(sys.argv[1])
