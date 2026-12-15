"""Freeze two one-parameter cost predictions before measuring separate inputs."""
from word_replay import *
import word_cases as wc,word_check as check,word_replay as wr
from statistics import mean,median
import hashlib
training=models
store=models/'forecast';store.mkdir(exist_ok=True)
keys=['two','four','six','chunk2','chunk4','chunk8','straddle','mirror']
def make(label,j):
    # chunkN partitions the very same 64 records and 8 entries per lane as
    # the prior 'eight' input. Only their owner sets per word are changed.
    if label.startswith('chunk'):
        size=int(label[5:])
        return [(w,24+size*q+i) for w in range(8)
               for q in [(j+w)%8] if q<8//size for i in range(size)]
    if label=='straddle':
        # 4 words with 2 bits/lane and four distinct owner pairs per word.
        return [(w,24+2*((j+w)%4)+i) for w in [0,1,5,7] for i in [0,1]]
    if label=='mirror':
        # The original still traverses all eight bits in each word. Overlap
        # between owners adds body hits without increasing the number of bits.
        return [(w,24+((j+w+offset)%8)) for w in range(8) for offset in [0,4]]
    fan={'two':2,'four':4,'six':6}[label]
    return [(w,24+(j+w)%fan) for w in range(8)]
def enable():
    wc.models=store;wc.cases=keys;wc.entries=make
    check.models=store
    wr.models=store;wr.cases=keys;wr.bench=keys;wr.qualified=lambda:[focus];wr.rp.qualified=wr.qualified
def price(label):
    lanes=masks(label)*4
    unions=[reduce(or_,x).bit_count() for x in zip(*lanes)]
    maxima=[max(v.bit_count() for v in x) for x in zip(*lanes)]
    load=[sum(v.bit_count() for v in row) for row in lanes]
    assert min(load)>0
    return sum(unions),sum(maxima),sum(load),sum(unions)-sum(maxima),sum(unions)-sum(load)/32
def plan():
    # Fit without an intercept to all 4 prior inputs and both orders/routes.
    obs=records(training/'gain.csv')
    assert len(obs)==16
    fit=[]
    for r in obs:
        before,after,hits,w,l=price(r['case'])
        assert int(r['before'])==32*before and int(r['after'])==hits
        fit.append((float(r['delta']),w,l))
    rate=lambda i:sum(t[0]*t[i] for t in fit)/sum(t[i]**2 for t in fit)
    a,b=rate(1),rate(2)
    enable()
    import io
    f=io.StringIO();out=csv.writer(f,lineterminator='\n')
    out.writerow('case group_steps local_steps body saves lane_saves wave_prediction lane_prediction input'.split())
    for label in keys:
        before,after,hits,w,l=price(label)
        assert hits==(512 if label=='mirror' else 256)
        if label.startswith('chunk'):
            assert before==64 and after==8*int(label[-1])
            assert all(len(make(label,i))==8 for i in range(8))
        cfg=''.join(' '.join(map(str,r))+'\n' for r in recipe(focus,label))
        out.writerow([label,before,after,hits,w,l,round(a*w,4),round(b*l,4),hashlib.sha256(cfg.encode()).hexdigest()])
    path=store/'predictions.csv'
    if path.exists():assert path.read_text()==f.getvalue()
    else:
        assert not (store/'series-check.csv').exists()
        path.write_text(f.getvalue())
    print('rates',a,b,'sha256',sha(path))
def cpu(way,n):
    enable()
    with (store/f'host-{n}.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('label path groups visits inner unequal late width blocks h290 h292 delta'.split())
        for q in records(store/'predictions.csv'):
            key=q['case']
            data=admission(focus,key,n,way)
            assert [r[2] for r in data[:2]]==[n*32*int(q['group_steps']),n*int(q['body'])]
            assert all(r[3]==n*int(q['body']) and sha(store/r[0]/'input.cfg')==q['input'] for r in data)
            w.writerows([[key,*r] for r in data])
            print(key,n,data[-1][-1],flush=True)
def results():
    plan()
    top={}
    for order in ['check','a','b']:
        table=records(store/('series-'+order+'.csv'))
        assert len(table)==4*len(keys)
        for v in table:
            assert v['hash']==focus and v['err290']==v['err292']==v['overlaps']=='0'
            if order=='check':continue
            assert v['samples']=='12'
            top[v['case'],order,v['kind']]=float(v['med'])
    t=[]
    with (store/'held.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('case wavemodel lanemodel msc_a msc_b direct_a direct_b measured wave_error lane_error'.split())
        for q in records(store/'predictions.csv'):
            k=q['case'];x,y=[float(q[v+'_prediction']) for v in ('wave','lane')]
            z=[top[k,o,r+'-stock']-top[k,o,r+'-guard'] for r in ('msc','direct') for o in 'ab']
            m=median(z)
            t.append((abs(m-x),abs(m-y)))
            out=[k,*[round(b,3) for b in [x,y,*z,m,m-x,m-y]]];w.writerow(out);print(*out)
        print('mean absolute errors',mean(a for a,b in t),mean(b for a,b in t))
if __name__=='__main__':
    arg=sys.argv[1]
    if arg=='plan':plan()
    elif arg=='cpu':cpu(sys.argv[2],int(sys.argv[3]))
    elif arg=='summary':results()
    else:enable();wr.sweep(*sys.argv[1:])

