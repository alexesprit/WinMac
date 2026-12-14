from pathlib import Path
import csv
root=Path(__file__).resolve().parents[2]
p=root/'msc/raw/demand-count.csv'
rows=list(csv.DictReader(p.open()))
assert len(rows)==len({r['hash'] for r in rows})==217
rt={r['hash']:r['name'] for r in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
print('population all hit full previous signed removed dxilBeforeB dxilAfterB')
for label,sub in [('all',rows),('active',[r for r in rows if float(r['touch'])>0])]+[(x,[r for r in rows if x in rt.get(r['hash'],'')]) for x in ('Resolve','Gather')]:
    print(label,len(sub),sum(int(r['removed'])>0 for r in sub),sum(r['removed']==r['signed']!='0' for r in sub),
          *(sum(int(r[k]) for r in sub) for k in ('prev_f16','signed','removed','prev_bytes','bytes')))
print('f16 drift',sum(r['prev_f16']!=r['f16'] for r in rows))
for r in sorted(rows,key=lambda r:-int(r['removed']))[:10]:
    print(r['hash'],r['signed'],r['removed'],rt.get(r['hash'],'-'))
