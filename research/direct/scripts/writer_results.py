"""Validate runner results, then identify main and other program regions separately."""
from writer_build import base, out, raw
import sys, statistics
sys.path.insert(0,str(base.parents[1]/'agx/scripts'))
from meta import info, rows, save, hashlib
def ident(v): return hashlib.sha256(v).hexdigest()

if __name__=='__main__':
    mode, = sys.argv[1:]
    lines = rows(raw/'heap.csv')
    assert len(lines)==98 and all(x['errors']=='0' for x in lines)
    result=[]
    for k in sorted(set(i['path'] for i in lines)):
        run = [i for i in lines if i['path']==k]
        assert sorted(int(i['trial']) for i in run)==list(range(14))
        rec = info(out/(k+'.archive.obj'))
        result.append([k, round(statistics.median(float(i['us']) for i in run if int(i['trial'])>=2),4),
            len(rec['main']),ident(rec['main']),len(rec['prefix']),ident(rec['prefix']),
            ident(rec['__GPU_METADATA']),len(rec['relocs'])])
    assert len(set(i[3] for i in result))==1
    save(raw/'heap-regions.csv','name median_us main_bytes main prefix_bytes prefix metadata relocs',result,mode)
    for row in result: print(*[str(v)[:19] for v in row])
