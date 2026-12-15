"""Score on exact-baseline controls. Offline first, then runtime archive creation
for unmatched baselines. Never submit the altered shaders for execution.
"""
from exp_corpus import *
def candidates():return read(rawdir/'candidates.csv')
def reference(row):
    stem=str(base.parent/'msc/artifacts'/row['src'])
    lib,air,code=[Path(stem+x).read_bytes() for x in ('.metallib','-typed.original.ll','.metallib.archive.bin')]
    assert [digest(b) for b in (lib,air,code)]==[row[k] for k in ('lib','air','code')]
    return lib,air.decode(),code
def build(folder,row,orig,src,name,mode,stage):
    count=list(map(int,row['shape'].split('x')))
    p=folder/(name+'.metallib')
    artifact=folder/(name+('.bin' if mode=='offline' else '.metallib.bin'))
    if stage=='audit':
        identity=folder/(name+'.txt.sha')
        assert identity.read_text()==digest(src.encode())+' '+digest(p.read_bytes())+'\n'
        return artifact.read_bytes()
    folder.mkdir(exist_ok=True)
    if not p.is_file():compile_one(folder,orig,src,math.prod(count),name)
    identity=folder/(name+'.txt.sha')
    text=digest(src.encode())+' '+digest(p.read_bytes())+'\n'
    if not identity.exists():identity.write_text(text)
    assert identity.read_text()==text
    if mode=='runtime' and not artifact.exists():
        with (folder/(name+'.log')).open('w') as log:
            sp.run([base.parent/'msc/artifacts/archive-panel',*map(str,count),p],check=True,stdout=log,stderr=log)
        extract(Path(str(p)+'.archive'))
    return artifact.read_bytes()
def classify(x,y):
    if len(x)!=len(y):return 'length',{}
    d=changes(x,y)
    if not d:return 'same',{}
    if any(j%2 or {a,b}!={164,165} for j,a,b in d):return 'other',{}
    return 'ok',{j:'exp2' if a==165 else 'log2' for j,a,b in d}
def run(q,mode,stage):
    h=q['hash'];folder=files/h
    lib,s,b=reference(q)
    ops=[p for p in matcher.finditer(s) if p[2]!='rsqrt']
    assert len(ops)==int(q['logexp']) and ops
    old=dict(scan(b));pred=dict(new.scan(b))
    assert len(old)==int(q['prior']) and len(pred)==int(q['modern'])
    assert old.items()<=pred.items()
    def call(tag,t):return build(folder,q,lib,t,tag,mode,stage)
    ctrl=call('baseline',s)
    plus=b'';status='baseline';score=['']*7
    if ctrl==b:
        plus=call('all',edits(s,ops,lambda _:True))
        status,obs=classify(b,plus)
        if status in ('ok','same'):
            score=[len(obs)]
            for pr in (old,pred):
                score.extend([len(obs.items()&pr.items()),len(obs.items()-pr.items()),len(pr.items()-obs.items())])
            tag=folder/(mode+'-sites.csv')
            if stage!='audit':
                with tag.open('w') as f:
                    w=csv.writer(f);w.writerow('pc op prev now seen window'.split())
                    for j,v in sorted(pred.items()|obs.items()):
                        w.writerow([j,v,int(j in old),int(j in pred),int(j in obs),b[j-6:j+4].hex()])
            else:
                data=read(tag)
                assert {int(i['pc']):i['op'] for i in data if i['seen']=='1'}==obs
                assert {int(i['pc']):i['op'] for i in data if i['now']=='1'}==pred
                assert all(bytes.fromhex(i['window'])==b[int(i['pc'])-6:int(i['pc'])+4] for i in data)
    return [h,status,len(ops),*score,digest(ctrl),digest(plus),len(plus)-len(b) if plus else '']
def panel(mode,stage):
    assert mode in ('offline','runtime') and stage in ('run','audit')
    version()
    source=[q for q in candidates() if int(q['logexp'])]
    if mode=='runtime':
        need={z['hash'] for z in read(rawdir/'offline.csv') if z['status']=='baseline'}
        source=[q for q in source if q['hash'] in need]
    report=rawdir/(mode+'.csv')
    done={q['hash']:q for q in read(report)} if report.exists() else {}
    header='hash status calls selectors old old_miss old_extra new miss extra control altered bytes_delta'.split()
    with report.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow(header)
        for q in source:
            h=q['hash']
            if stage=='audit':assert list(map(str,run(q,mode,stage)))==list(done[h].values())
            elif h not in done:
                row=run(q,mode,stage)
                w.writerow(row);print(h[:4],*row[1:10],flush=True)
    assert len(read(report))==len(source)
    print(mode,stage,Counter(q['status'] for q in read(report)))
if __name__=='__main__':panel(*sys.argv[1:])

