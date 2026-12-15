"""Compare timings by trial to expose changes between neighboring dispatches."""
from pathlib import Path
import csv,statistics as st
r=Path(__file__).resolve().parents[1]/'raw'
def series(label,program):
    data={}
    with (r/label/program/'samples.csv').open() as fp:
        for row in csv.DictReader(fp):
            key=Path(row['path']).stem[len('large_'+program+'_'):]
            t=int(row['trial'])
            assert float(row['us'])>0 and not int(row['errors'])
            if t>=2:data.setdefault(key,{})[t]=float(row['us'])
    assert all(set(v)==set(range(2,18)) for v in data.values())
    return data
def ratios(labels):
    for label in labels:
        for p in sorted((r/label).glob('*/samples.csv')):
            name=p.parent.name;data=series(label,name)
            base='v0' if 'v0' in data else 'v2' if label=='lock-traffic' else 'v3'
            for n,vs in data.items():
                med=st.median(vs.values())
                comparison=st.median(vs[t]/data[base][t] for t in vs)
                yield [label,name,n,round(med,4),base,round(comparison,5)]
if __name__=='__main__':
    with (r/'lock-ratios.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('run case path median_us reference median_ratio'.split())
        for row in ratios(['lock-scale','lock-back','lock-positions','lock-traffic']):
            w.writerow(row)
