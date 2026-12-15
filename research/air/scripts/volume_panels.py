"""Short paired volume loop sweep on complete inputs. Original descriptors and guard."""
from volume import *
from statistics import median
def config():
    for h in [run.g,run.other]:
        for route in ['msc','direct']:
            for rev in (0,1):
                yield (h,route,['01','02','08'],0,1,rev,'factor')
    for h,route in [(run.g,'msc'),(run.other,'direct')]:
        for rev in (0,1):
            yield (h,route,['10','01','11']+(['00'] if route=='msc' else []),3,0,rev,'off')
def sweep(mode,seq=config,tag='panels'):
    tried=set();data=[]
    for h,route,kinds,fixture,priv,rev,group in seq():
        for k in kinds:
            if (h,route,k) not in tried:
                inputs(h,route,k,'build' if mode=='build' else 'audit')
                tried.add((h,route,k))
        if mode=='build':continue
        rows=trial(h,route,kinds,fixture,priv,rev,mode,group)
        name=rows[0][0]
        meta=json.loads((r/name/'meta.json').read_text())
        order=meta['order'];timing=run.read(r/name/'times.csv')
        ts={k:[float(x['us']) for x in timing if x['trial']!='0' and order[int(x['index'])]==k] for k in order}
        assert all(len(x)==8 for x in ts.values())
        for row in rows:
            k=row[3]
            if k=='msc' and route=='direct':continue
            deltas=[100*(x/y-1) for x,y in zip(ts[k],ts[route])]
            body=info(d/name/(k+'.metallib.archive.obj'))['main']
            sites=[t for t in stores(body) if t.dim=='3']
            data.append([name,h[:4],route,fixture,priv,rev,group,k,row[7],round(median(deltas),2),
                        sum(x<0 for x in deltas),len(sites),len(body),row[6]])
    if mode=='build':return
    path=r/(tag+'.csv')
    header='tag h route input private rev panel build us paired wins sites bytes exact'
    rows=[header.split()]+[list(map(str,x)) for x in data]
    if mode=='run':
        with path.open('w') as f:csv.writer(f).writerows(rows)
    assert list(csv.reader(path.open()))==rows
    print(tag,len(data),'builds',sum(s[-1] for s in data),'exact images')
if __name__=='__main__':sweep(sys.argv[1])
