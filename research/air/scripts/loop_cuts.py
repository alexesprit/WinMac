"""Matched pass-stop controls with input and invocation log retained per cutoff."""
from loop_slice import *
archive=FunctionType(ac.archive.__code__,dict(vars(ac),logs=locus))
selected=[2,3,8,9,13,14,15,16,27,28,32,-1]
def library(n,arm='stock',unit=h):
    if n in (2,-1):return lib(unit,arm,'closed' if n==2 else 'lsr')
    return work/(unit+'-cuts')/(arm+'-'+str(n)+'.metallib')
def passes(task):
    compressed=locus/f'{h}-stock.log.gz'
    pos=gzip.decompress(compressed.read_bytes()).decode().splitlines()
    meta=rows(locus/f'{h}-stock-changes.csv')
    data=[]
    for r in meta:
        n=int(r['number'])
        if n<3:continue
        idx=int(r['index']);i=idx
        while i<len(pos) and not pos[i].startswith('BISECT: '):i+=1
        phis=[v for v in pos[idx:i] if ' = phi i32 ' in v and '%lsr.iv' in v and ' = phi' in v]
        steps=[v for v in pos[idx:i] if '%lsr.iv.next' in v and ' = add ' in v]
        iv=sorted(int(re.search(r'\[ (\d+), ',v)[1]) for v in phis)
        if len(iv)==5:
            assert iv==[401,402,403,404,424] and len(steps)==5
            assert all(v.endswith(', 4') for v in steps)
        data.append([n,r['target'].split('containing: ')[1].split('<')[0],i-idx,len(iv),len(steps),json.dumps(iv)])
    assert len(data)==27 and [x[0] for x in data if x[3]==5]==[3,9,14,16,28]
    save(locus/'visits.csv','visit block trace_lines phi adds origins',data,task)
def build_cuts(task):
    passes(task)
    data=[]
    a=source(h,'stock').read_bytes()
    original=lib(h,'stock','orig').with_suffix('.ll').read_text()
    for n in selected:
        file,msg=cut(task,n)
        p=library(n)
        view=p.with_suffix('.ll')
        if task=='run' and not p.exists():
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(pack(a,file.read_bytes()))
        assert unwrap(p.read_bytes())==file.read_bytes()
        if task=='run' and not view.exists():view.write_text(typed(file.read_bytes()))
        t=view.read_text()
        assert edges(t)==edges(original)
        ids=re.findall(r'^  %lsr\.iv\d* = phi i32 (.*)$',t,re.M)
        data.append([n,sha(file),sha(msg),sha(p),sha(view),len(ids),sum('[ 401, ' in x for x in ids),
                     *[metrics(t)[k] for k in ['br','phi','add','shl','lshr','icmp']]])
        print('cut',n,*data[-1][5:],flush=True)
    save(locus/'cuts.csv','n bc trace lib text iv clusters br phi add shl lshr icmp',data,task)
def capture_cuts(task):
    data=[]
    for n in selected:
        p=library(n)
        if n in (2,-1):
            fn=FunctionType(ac.archive.__code__,dict(vars(ac),logs=raw))
            rec=fn('audit',p,['32','1','1'])
        else:rec=archive(task,p,['32','1','1'])
        data.append([n,sha(p),*rec]);print('archive',n,rec[3][:9],*rec[4:7],flush=True)
    save(locus/'cuts-native.csv','n lib archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj',data,task)
if __name__=='__main__':
    fn,task=sys.argv[1:]
    {'build':build_cuts,'native':capture_cuts}[fn](task)
