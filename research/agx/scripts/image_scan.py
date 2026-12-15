"""Compare the public store signature with controlled programs and archived RT bodies."""
from pathlib import Path
from collections import Counter
import re,sys,csv,hashlib
base=Path(__file__).resolve().parents[1]
root=base.parent
d=base/'artifacts/image';r=base/'raw/image'
for x in (d,r): x.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def matches(b):
    for p in range(0,len(b)-17,2):
        if b[p]&15==5 and b[p+4]==36 and b[p+6:p+8]==b'\xa0\x02':
            yield p,b[p:p+18]
def public(x):return x[9]==128
def census():
    sys.path.insert(0,str(root/'rt/scripts'))
    import family_screen as f
    with (r/'screen.csv').open('w') as o,(r/'screen-sites.csv').open('w') as o2:
        w=csv.writer(o);sites=csv.writer(o2)
        w.writerow('hash family route d2 d3 tb loose strict extra other body'.split())
        sites.writerow('hash family route pc strict candidate'.split())
        for h,q in f.rows.items():
            for route in ('msc','direct'):
                b=Path(str(f.lib(h,route))+'.archive.bin').read_bytes()
                air=f.raw(h,route)
                calls=Counter(re.findall(r'call void @air\.write_(\w+)',air))
                vals=list(matches(b))
                for p,x in vals:sites.writerow([h,q['family'],route,p,int(public(x)),x.hex()])
                w.writerow([h,q['family'],route,calls['texture_2d'],calls['texture_3d'],calls['texture_buffer_1d'],
                    len(vals),sum(public(x) for p,x in vals),sum(x[9]==129 for p,x in vals),
                    sum(x[9] not in (128,129) for p,x in vals),sha(b)])
    rec=list(csv.DictReader((r/'screen.csv').open()))
    for fam in ['Resolve','Gather']:
        for route in ['msc','direct']:
            z=[q for q in rec if q['family']==fam and q['route']==route]
            print(fam, route,len(z),[sum(int(q[k]) for q in z) for k in 'd2 d3 tb loose strict extra other'.split()])
if __name__=='__main__':census()
