"""Check every saved result. Timings only for variants that agree with stock."""
from nested_device import *
def audit(full):
    tables={};expected={'lit-shift':12,'lit-plus':20,'lit-all':4,'lit-tilt':4}
    shots=Counter()
    for n,order in [(1,'check'),(256,'check'),(256,'a'),(256,'b')]:
        data=records(ledger/f'compare-{n}-{order}.csv')
        assert len(data)==64
        if full:
            for label in labels:
                original=[list(z.values()) for z in data if z['label']==label]
                assert [list(map(str,row)) for row in submit('audit',label,n,order)]==original
        for v in data:
            label=v['label'];key=v['path'];s,k=key.split('-')
            assert v['cpu_self']==v['gpu_msc']=='0'
            assert int(v['cpu_stock'])==int(v['gpu_stock'])==(n*expected.get(label,0) if k=='naive' else 0)
            if k=='stock':assert sha(Path(str(path(s,k))+'.archive.bin'))==v['native']
            assert shots.setdefault(key,v['native'])==v['native']
            if order!='check':
                assert int(v['samples'])==6 and float(v['min'])>0
                tables[label,order,key]=v
    assert len(shots)==8
    with (ledger/'deltas.csv').open('w') as f:
        w=csv.writer(f);w.writerow('label route order stock inner both delta_us delta_pct'.split())
        for label in labels:
            for route in stages:
                msg=[]
                for o in ('a','b'):
                    a,i,c=[float(tables[label,o,route+'-'+mode]['med']) for mode in ('stock','inner','both')]
                    vals=[round(r,4) for r in (a,i,c,a-c,100*(1-c/a))]
                    w.writerow([label,route,o,*vals])
                    msg.append(' '.join(f'{v:.2f}' for v in vals))
                print(label,route,*msg)
if __name__=='__main__':audit('audit' in sys.argv)
