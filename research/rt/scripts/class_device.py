"""Standalone classification. Preserve per-dispatch order and check full backing stores."""
from class_model import *
from statistics import median
modes=['msc','direct']
reps=4
def build_device():
    sp.run(['xcrun','clang++','-std=c++17','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',
        src/'class_device.mm','-o',ca/'device'],check=True)
def bindings():
    return [cg/'native'/f'{classify}-{route}-0.metallib' for route in modes]
def run(tag,paths):
    d=ca/tag;e=cm/tag
    d.mkdir(exist_ok=True);e.mkdir(exist_ok=True)
    cmd=[ca/'device',d,*map(str,cases[tag]),str(reps),*paths]
    meta=e/'info.json';table=e/'samples.csv'
    spec=dict(cmd=list(map(str,cmd)),libs=list(map(sha,paths)),fixture=sha(src/'class_inputs.hpp'),
              device=sha(ca/'device'),archives=[sha(Path(str(p)+'.archive')) for p in paths])
    if meta.exists():
        assert json.loads(meta.read_text())==spec
        return
    if table.exists():raise RuntimeError('preserve interrupted trial before rerunning '+tag)
    with table.open('w') as out,(e/'stderr.log').open('w') as err:
        sp.run(cmd,stdout=out,stderr=err,check=True,timeout=60)
    meta.write_text(json.dumps(spec,indent=2))
def words(stem,slot):
    return memoryview(Path(str(stem)+f'-{slot}.bin').read_bytes()).cast('I')
def lists(stem,n,slot):
    header=words(stem,281 if slot==280 else 278)
    payload=words(stem,slot)
    assert len(header)==32*8 and len(payload)==32*n
    assert all(v==0 for i,v in enumerate(header) if i%8)
    for bucket,k in enumerate(header[::8]):
        assert k<=n
        row=payload[n*bucket:n*(bucket+1)]
        assert all(v==0xfeedfad5 for v in row[k:])
        yield bucket,list(row[:k])
def metrics(peers):
    # Identical X/Y key semantics to Gather. Distinct upper bits preserved for checks.
    jumps=[];rows=0;neighbors=0;down=0
    for i,j in zip(peers,peers[1:]):
        x,y=i&255,(i>>8)&255;u,v=j&255,(j>>8)&255
        jumps.append(abs(x-u)+abs(y-v))
        rows+=y==v;neighbors+=u==x+1 and y==v
        down+=(j&65535)<(i&65535)
    return [len(jumps),sum(jumps),rows,neighbors,down]
def score(tag,paths,mode):
    if mode=='run':run(tag,paths)
    e=cm/tag;d=ca/tag
    spec=json.loads((e/'info.json').read_text())
    assert spec['libs']==list(map(sha,paths)) and spec['fixture']==sha(src/'class_inputs.hpp')
    n=cases[tag][0]*cases[tag][1]
    vals=read(e/'samples.csv')
    assert len(vals)==len(paths)*(reps+1)
    summary=[];order=[]
    for k,row in enumerate(vals):
        r,j,i=map(int,[row['trial'],row['position'],row['index']])
        assert (r,j)==divmod(k,len(paths)) and (r+j)%len(paths)==i
        c0,c1,g0,g1,b,t=map(int,[row[x] for x in 'c0 c1 g0 g1 begin end'.split()])
        assert c1>c0 and g0<=b<t<=g1
        assert abs(float(row['us'])-1.e-3*(t-b)*(c1-c0)/(g1-g0))<1e-6
        stem=d/f'{r}-{i}';original=ca/tag
        for slot in (280,279):
            reference=list(lists(original,n,slot))
            actual=list(lists(stem,n,slot))
            for (bucket,expected),(q,keys) in zip(reference,actual):
                assert q==bucket and sorted(keys)==sorted(expected),(tag,r,i,slot,bucket,len(keys),len(expected),keys[:2],expected[:2])
                if not keys:continue
                order.append([tag,r,modes[i],slot,bucket,len(keys),*metrics(keys),hashlib.sha256(struct.pack(f'<{len(keys)}I',*keys)).hexdigest()])
        summary.append([tag,r,modes[i],row['us'],row['command'],*record(stem,n)])
    print(tag,[round(median(float(z[3]) for z in summary if z[1] and z[2]==route),2) for route in modes],flush=True)
    return summary,order
def batch(mode,tags):
    trial('audit')
    paths=bindings()
    records=[];ordering=[]
    for tag in tags or cases:
        report,order=score(tag,paths,mode);records.extend(report);ordering.extend(order)
    if not tags:
        store_table(cm/'device.csv','tag trial route us command counts0 keys0 counts1 keys1',records,mode)
        store_table(cm/'order.csv','tag trial route slot class count pairs distance row adjacent down sha',ordering,mode)
    print('device dispatches',len(records),'nonempty class lists',len(ordering))
if __name__=='__main__':
    if sys.argv[1]=='build':build_device()
    else:batch(sys.argv[1],sys.argv[2:])
