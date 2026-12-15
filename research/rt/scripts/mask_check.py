"""Numerics, exact comparisons and paired timings with output files from both orders."""
from pathlib import Path
import hashlib,json,statistics,math,csv
base=Path(__file__).resolve().parents[1]/'raw'
dirs=[base/('mask-'+label) for label in ['fwd','rev']]
def read(p):return p.read_bytes()
def vec(p):return memoryview(read(p)).cast('d')
def names(p):return [Path(x).stem.removeprefix('profile_') for x in json.loads((p/'programs.json').read_text())]
def main():
    assert names(dirs[0])==names(dirs[1])[::-1]
    times={}
    for d in dirs:
        times[d]={}
        for r in csv.DictReader((d/'times.csv').open()):
            key=int(r['case']),int(r['mode'])
            times[d].setdefault(key,[]).append(float(r['us']))
        assert len(times[d])==117 and all(len(v)==12 and min(v)>0 for v in times[d].values())
    for p in dirs[0].glob('*.archive.bin'):
        assert read(p)==read(dirs[1]/p.name)
    for tag in ['pass','all']:
        for m,version in [('2','uniform'),('3','lane')]:
            prefix='profile_'+tag
            assert read(dirs[0]/(prefix+m+'.metallib.archive.bin'))==read(dirs[0]/(prefix+'1_'+version+'.metallib.archive.bin'))
    with (base/'mask-comparisons.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('case mode cpu_full diff_vs_pass1 diff_vs_all1 max_abs max_scaled forward_us reverse_us'.split())
        total=bad=matches=maxscaled=0
        for c in range(9):
            ans=[vec(dirs[0]/f'oracle-{c}-{j}.bin') for j in [0,1]]
            for filename in [f'input-{c}.bin','table.bin']:assert read(dirs[0]/filename)==read(dirs[1]/filename)
            items={}
            for j,n in enumerate(names(dirs[0])):
                data=read(dirs[0]/f'output-{c}-{j}.bin')
                assert data==read(dirs[1]/f'output-{c}-{12-j}.bin')
                assert data[-256:]==b'\xff'*256 and len(data)==524544
                items[n]=data[:-256]
            assert items['k1']==items['k3']
            assert len({v for k,v in items.items() if k.startswith('pass') or k in ['all3','all1_lane']})==1
            assert items['all1']==items['all2']==items['all1_uniform']
            for j,(n,b) in enumerate(items.items()):
                full=int(n in ['all1','all2','all1_uniform'])
                def diff(ref):
                    a=items[ref]
                    return 0 if a==b else sum(l!=r for l,r in zip(memoryview(a).cast('I'),memoryview(b).cast('I')))
                da,db=diff('pass1'),diff('all1')
                y=memoryview(b).cast('f')
                assert all(map(math.isfinite,y))
                absmax=max(abs(l-r) for l,r in zip(y,ans[full]))
                scaled=max(abs(l-r)/max(1,abs(r)) for l,r in zip(y,ans[full]))
                maxscaled=max(maxscaled,scaled)
                if n=='all1':
                    bad+=da; total+=len(y)
                    matches+=int(da==0)
                w.writerow([c,n,full,da,db,'%.6g'%absmax,'%.6g'%scaled,
                            *[round(statistics.median(times[d][c,p]),3) for d,p in zip(dirs,[j,12-j])]])
        print('unexpected local substitution',bad,'different words out of',total,'matching cases',matches,'max scaled',maxscaled)
        assert matches==2 and maxscaled<2e-5
if __name__=='__main__':main()
