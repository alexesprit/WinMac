"""Summary over distinct active compute shaders and hot RT hashes.
Static site counts and activity-log touches are not GPU-time measurements."""
from pathlib import Path
import csv,collections
here=Path(__file__).resolve().parents[1]
r=here/'raw'
rows={row['hash']:row for row in csv.DictReader((r/'sites.csv').open())}
header=list(next(iter(rows.values())))
for rec in csv.reader((r/'retry.csv').open()):
    rows[rec[0]]=dict(zip(header,rec))
assert len(rows)==770
with (r/'joined.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=header)
    w.writeheader();w.writerows(rows.values())
rt=collections.defaultdict(set)
for row in csv.DictReader((here.parent/'rt/artifacts/hot.csv').open()):
    rt['Gather' if 'Gather' in row['name'] else 'Resolve'].add(row['hash'])
active={h for h,row in rows.items() if float(row['touch'])}
assert len(active)==744
print('name inputs success f16_shaders f16_sites votes_shaders vote_sites dropped_barriers matched_both')
for name,subset in [('active',active),*rt.items(),('all',rows)]:
    ok=[rows[h] for h in subset if rows[h]['status']=='ok']
    stats=[(int(x['f16']),int(x['votes']),int(x['removed'])) for x in ok]
    print(name,len(subset),len(ok),sum(a>0 for a,b,c in stats),sum(a for a,b,c in stats),sum(b>0 for a,b,c in stats),
          sum(b for a,b,c in stats),sum(c for a,b,c in stats),sum(a>0 and b>0 for a,b,c in stats))
for field in ['f16','votes']:
    print(field,'top active',[(x['hash'],x[field],x['touch']) for x in sorted([rows[h] for h in active if rows[h]['status']=='ok'],key=lambda x:(-int(x[field]),x['hash']))[:5]])
for h in ['0a5ecfee6b79e13b','5cf00dc39042edaf','f8425d3c03df62a0','9a6eb0b35e956927','87df99711607dd60']:
    print(' '.join(str(x) for x in rows[h].values()))
