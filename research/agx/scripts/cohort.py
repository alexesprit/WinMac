"""Cross-target comparisons on all profiled Resolve and Gather pipelines.
Reuse the 4 prior comparisons and the study's archived-body extractor."""
from pathlib import Path
import sys,csv,hashlib,os,json,struct,subprocess as sp,collections
from elementary_cross import driver
from program_pairs import info
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'rt/scripts'))
from series import file,sha
a=root/'agx/artifacts';r=root/'agx/raw';d=a/'cohort';w=r/'cohort'
for folder in [d,w]:folder.mkdir(exist_ok=True)
def rows(p):return list(csv.DictReader(p.open()))
def save(p,header,data,mode):
    s=[header.split()]+[list(map(str,q)) for q in data]
    if mode=='run':
        with p.open('w') as f:csv.writer(f).writerows(s)
    assert list(csv.reader(p.open()))==s
series=rows(root/'rt/raw/series.csv')
prior={q['name']:q for q in rows(r/'cross.csv') if q['name'] in {x['hash'] for x in series}}
focus=next(u['hash'] for u in series if u['hash'].startswith('9a6e'))
def cases():
    for v in ('copy','same','early'):
        key=focus+'-'+v
        yield key,root/'air/artifacts/rtcv'/(key+'.metallib')
    for q in series:
        h=q['hash'];p=file(h,'.metallib')
        assert sha(p)==q['libhash'] and sha(file(h,'.metallib.archive.bin'))==q['nativehash']
        yield h,p
def direct():
    for q in series:
        h=q['hash']
        yield h+'-direct',root/'direct/artifacts/rt'/(h+'-rt.metallib')
def base(key):return a/'cross' if key in prior else d
def generate(seq=cases,label='extra'):
    table=w/(label+'.csv')
    todo={q['name']:q for q in rows(table)} if table.exists() else {}
    job=driver(d)
    with table.open('a',buffering=1) as f:
        job.w=csv.writer(f)
        if not f.tell():job.w.writerow('name input runtime g17g g17s same_arch same_runtime'.split())
        for key,p in seq():
            if key in prior or key in todo:continue
            b=p.read_bytes()
            assert b[b.index(b'NAME')+6:].split(b'\0')[0]==b'main'
            job.compile_one(key,p,'main',Path(str(p)+'.archive.bin').read_bytes(),32)
            print(key,flush=True)
if __name__=='__main__':generate()
