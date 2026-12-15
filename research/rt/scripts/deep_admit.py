"""Admission matrix for nonzero shading. Keep exact configs, traces and results."""
from deep_uniform import *
def recipe(m):
    return inputs(m)+matrix()+[(0,65,355,2,3)]
def tag(m,n):return f'finite-{m}-{n}'
def headers():
    return [deep/'cpu',deep/(focus+'.ops'),deep/(focus+'.slots')]
def compare(t,n):
    d=raw/t;info=json.loads((d/'cpu.json').read_text())
    assert info['hashes']==[sha(f) for f in headers()] and info['args'][3:5]==['2',str(n)]
    p=check(d,n)
    s=(d/'cpu.log').read_text()
    assert 'nonfinite_comparisons=0 partial_masks=0' in s
    h=[line.split() for line in s.splitlines() if line.startswith('handle ')]
    assert len(h)==int(re.search('handles=(\\d+)',s)[1]) and all(i==j and int(i)<320 for _,_,_,i,j in h)
    dims=dict(tuple(map(int,line.split())) for line in headers()[2].read_text().splitlines())
    dims.update({0:2,300:11,301:11,302:10,303:11})
    ann={r['name']:r for r in csv.DictReader((raw/'dynamic.csv').open())}
    for _,k,_,x,y in h:
        z=ann[k]
        assert not z['slot'] or x==z['slot'],(k,x,z)
        a,b=dims[int(x)],int(z['kind'])
        assert a==b or a==11 and b==12 or int(x)==302 and b==11,(k,x,a,b)
    counts=re.search(r'steps=(\d+) blocks=(\d+)',s)
    return [t,n,*counts.groups(),len(h),s.count('reduction '),str(p),sha(d/'ref-294.bin')]
def panel(way,groups):
    path=raw/('admit-'+'-'.join(map(str,groups))+'.csv')
    with path.open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('tag groups steps blocks handles OR first sha'.split())
        for n in groups:
            for m in range(1,6):
                t=tag(m,n)
                if way=='cpu':
                    with redirect_stdout(io.StringIO()):z=run(t,2,n,99999 if n==1 else 0,True,recipe(m))
                    print(t,z.returncode,flush=True)
                assert cfg(t)==recipe(m)
                row=compare(t,n)
                w.writerow(row);print(*row[:-1],flush=True)
if __name__=='__main__':panel(sys.argv[1],list(map(int,sys.argv[2:])))
