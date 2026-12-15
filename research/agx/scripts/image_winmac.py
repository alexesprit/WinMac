"""Frozen scan, keeping static candidates distinct from executed stores."""
from image_scan import *
from image_view import stores
sys.path.insert(0,str(root/'rt/scripts'))
import class_holdout as f

def files():
    for h in f.allclasses:
        for route in ['msc','direct']:
            for split in [0,1]:
                d=f.fa/'pso' if h in f.family else f.cg/'native'
                lib=d/f'{h}-{route}-{split}.metallib'
                src=f.slotlib(h,route) if split else f.libpath(h,route)
                assert f.sha(src)==f.sha(lib)
                ll=src.with_suffix('.ll') if split else f.textpath(h,route)
                yield 'Gather',h,route,split,lib,ll
    for h,q in f.rows.items():
        if q['family']!='Resolve':continue
        for route in ['msc','direct']:
            ll=f.file(h,'-typed.original.ll') if route=='msc' else f.direct/(h+'-rt-final.ll')
            yield 'Resolve',h,route,0,f.lib(h,route),ll
def record():
    z=Counter()
    with (r/'winmac.csv').open('w') as a,(r/'regions.csv').open('w') as b:
        rows=csv.writer(a);sites=csv.writer(b)
        rows.writerow('family hash route split writes3 other_writes candidates3 other_candidates labels3 old extras upper main'.split())
        sites.writerow('family hash route split pc dim dtype uniform direct bytes'.split())
        for fam,h,route,split,lib,ll in files():
            blob=Path(str(lib)+'.archive.bin').read_bytes()
            code=ll.read_text()
            source=Counter(re.findall(r'call void @air\.write_(\w+)',code))
            entries=list(stores(blob,True))
            for k in entries:sites.writerow([fam,h,route,split,k.pc,k.dim,k.dtype,k.uniform,k.direct,k.code.hex()])
            old=sum(public(x) for _,x in matches(blob))
            volume=[t for t in entries if t.dim=='3']
            labels={t.uniform for t in volume}
            upper=sum(t.code[9]==129 for t in entries)
            other=len(entries)-len(volume)
            if fam=='Gather':
                assert source=={'texture_3d':4,'texture_2d':8}
                assert len(volume)==16 and other==8 and len(labels)==2 and None not in labels
                assert [h.uniform for h in volume]==[volume[0].uniform,volume[1].uniform]*8
            z[fam,split,len(volume),source['texture_3d']]+=1
            rows.writerow([fam,h,route,split,source['texture_3d'],sum(source.values())-source['texture_3d'],
                len(volume),other,' '.join(map(str,sorted(labels,key=str))),old,len(entries)-old,upper,sha(blob)])
    print(z)
if __name__=='__main__':record()
