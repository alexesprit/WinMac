"""Activate an unvisited coefficient loop in the *intact* typed Resolve fixture."""
from typed_mix import *
directory=root/'rt/artifacts/coeff'
results=root/'rt/raw/coeff'
for f in directory,results:f.mkdir(exist_ok=True)
def original(mode):
    path=results/'previous.csv'
    data=[]
    for p in sorted(save.glob('*/cpu.csv')):
        rec={int(q['block']):int(q['hits']) for q in csv.DictReader(p.open())}
        if len(rec)<1200:continue
        data.append([p.parent.name,sha(p),*[rec[b] for b in [498,772,794,811,1130,1131,1132,1134]]])
    head='profile sha b498 b772 b794 b811 b1130 b1131 b1132 b1134'.split()
    if mode=='run':
        with path.open('w') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(data)
    assert [head,*[list(map(str,r)) for r in data]]==list(csv.reader(path.open()))
    print('previous CPU walks',len(data),[sum(q[i]>0 for q in data) for i in range(2,len(head))])
def config(key,count=4,flag=True,scale=1.,slot=3):
    a=parts(key)
    for i in range(24):
        n=count if isinstance(count,int) else count[i%len(count)]
        assert 0<=n<256
        a.extend([(0,73,i*128+6,int(flag)<<24,1),(0,73,i*128+15,n<<24,1)])
        for j in range(8):
            a.append(buf(73,512*i+160+32*j+12,scale if j==slot else 1.))
    return a
def probe(mode):
    for k,c,flag,scale in [('base',4,False,0),('skip',0,True,0),('first',1,True,0),('one',2,True,0),
                           ('early',3,True,0),('four',4,True,0),('full',8,True,0),('power',9,True,1),('half',4,True,.5)]:
        p=results/('probe-'+k)
        cfg=config('fan1',c,flag,scale)
        if mode=='run':
            assert not p.exists()
            trial(p,cfg,1)
        j=json.loads((p/'cpu.json').read_text())
        assert j['config']==sha(p/'input.cfg') and j['hashes']==[sha(Path(n)) for n in j['args'][:3]]
        assert [tuple(map(int,x.split())) for x in (p/'input.cfg').read_text().splitlines()]==cfg
        if j['status']!=0:
            print(k,'failed',j['status'],(p/'cpu.log').read_text().splitlines()[-1][:100]);continue
        walks={int(row['block']):int(row['hits']) for row in csv.DictReader((p/'cpu.csv').open())}
        print(k,*[walks[i] for i in [1130,1131,1132,1134,1138,1140,1154]],
              *[(p/f'ref-{t}.bin').read_bytes()[:4].hex() for t in (290,292)])
if __name__=='__main__':original(sys.argv[1]);probe(sys.argv[1])
