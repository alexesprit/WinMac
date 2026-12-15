"""Join the four complete schedules against the exact earlier dispatch histogram."""
from shapes import *
from collections import defaultdict
sys.path.insert(0,str(root/'agx/scripts'))
from distance import offsets

def tables():
    ids=['current','signed','tagged','air','msl','direct','heap','texture','texturef']
    with (raw/'per-frame.csv').open('w') as f,(raw/'per-layout.csv').open('w') as g:
        frames=csv.writer(f);frames.writerow(['split','frame','count',*ids])
        layouts=csv.writer(g);layouts.writerow(['split','h','count',*ids])
        for split,runs in enumerate([('full','heapall'),('split','heapsplit')]):
            values=defaultdict(dict)
            for run in runs:
                path=raw/run
                checked=json.loads((path/'checked.json').read_text())
                assert checked['sha256']==sha(path/'outputs.bin') and checked['stock_errors']==0
                for row in csv.DictReader((path/'medians.csv').open()):
                    key=tuple(int(row[k]) for k in ['h','m','k','n','slice'])
                    for k in ids:
                        # Use the first (six-way comparison) baseline throughout.
                        if k in row:values[key].setdefault(k,float(row[k]))
            assert len(values)==68 and all(set(x)==set(ids) for x in values.values())
            total=defaultdict(Counter);per=defaultdict(Counter);nums=Counter();freq=Counter()
            for row in csv.DictReader((work/'frequency.csv').open()):
                frame,h,m,k,n,s,num=map(int,row.values())
                nums[frame]+=num;freq[h]+=num
                for v,us in values[h,m,k,n,s].items():
                    total[frame][v]+=num*us/1000
                    per[h][v]+=num*us/1000
            assert sum(nums.values())==2592
            for i in sorted(nums):frames.writerow([split,i,nums[i],*[round(total[i][v],5) for v in ids]])
            for h in sorted(freq):layouts.writerow([split,h,freq[h],*[round(per[h][v],5) for v in ids]])
            print('split',split,dict(Counter(nums.values())),[round(sum(x[v] for x in total.values())/len(nums),3) for v in ids])

def stages():
    with (raw/'regions.csv').open('w') as f:
        w=csv.writer(f);w.writerow('h name dxil_bytes air_buffer_reads texture_fences wg_fences metallib agx edge_count back_distances'.split())
        for p in sorted(work.glob('h?-*.metallib')):
            binary=Path(str(p)+'.archive.bin')
            if not binary.exists():continue
            b=binary.read_bytes()
            h,name=p.stem.split('-',1)
            ll=next((q.read_text() for suffix in ['.ll','-typed.original.ll'] if (q:=work/(p.stem+suffix)).exists()),None)
            dx=p.with_suffix('.dxil')
            stats=[sum(1 for line in ll.splitlines() if 'call ' in line and '@air.'+s in line)
                   for s in ['read_texture_buffer_1d','fence_texture_buffer_1d','wg.barrier']] if ll else ['']*3
            edges=list(offsets(b))
            w.writerow([h,name,dx.stat().st_size if dx.exists() else '',*stats,p.stat().st_size,len(b),len(edges),
                        ' '.join(map(str,[i-j for i,j in edges if i>j]))])
if __name__=='__main__':tables();stages()
