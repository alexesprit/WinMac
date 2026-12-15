"""Prospective key experiment. Supply an unused, low-two-bits-clear seed per fresh run."""
from fc_pack import *
def prepare_files(task,p,seed):
    d=directory(task,p)
    f=d/'case3.archive.script'
    check_script(p,f,[8,4,1],keys4)
    assert p.with_suffix('.final.ll').read_text().count(' = and i32 %study.fc.')==3
    for offset in [seed,seed+4]:
        data=json.loads(f.read_text())
        for spec in data['function_descriptors']['specialized_function_descriptors']:
            if 'constant_values' in spec:
                value,=spec['constant_values']
                value['value']['data']+=offset
        short=f'novel{offset}'
        source=d/(short+'.script')
        assign(task,source,json.dumps(data,indent=2))
        check_script(p,source,[8,4,1],[-1,*range(offset,offset+4)])
        path=d/(short+'0.archive')
        offline(task,p.stem+'-'+short,p,source,path)
        blob=path.read_bytes()
        texts=[pg.sections(case(p,k))['__TEXT'] for k in keys4]
        assert all(blob.count(t)==texts.count(t)for t in texts)
def measure(task,p,seed,index):
    d=directory('audit',p)
    x,y=seed,seed+4
    if index%2:x,y=y,x
    seen={-1:('known',0)}
    result=[]
    # A pair from the other file is deliberately missed in round 0,
    # then presented with the right file next to two untouched values.
    low_first=index%2
    half=2 if index//2 else 0
    target=[half,half^2,half+1,(half^2)+1]
    groups=[
        (x,[-1,x+target[1],y+target[0],x+target[2],y+target[2],x+target[0],x+target[3]]),
        (y,[-1,y+target[0],y+target[1],y+target[3],y+target[2],x+target[1]]),
        (x,[-1,x+3,x+2,x+1,x,y,y+1]),
        (y,[-1,y+3,y+2,y+1,y,x,x+1])]
    for i,(offset,ks)in enumerate(groups):
        if low_first:ks=ks[:1]+ks[:0:-1]
        label=p.stem+f'-cold{seed}-{i}'
        hits=[b==-1 or offset<=b<offset+4 for b in ks]
        data=desc(task,label,'read',p,d/f'novel{offset}',[8,4,1],[(k,0)for k in ks],hits)
        for j,(v,k,hit)in enumerate(zip(data,ks,hits,strict=True)):
            kind,_=seen.get(k,('new',None))
            result.append([p.stem,i,j,offset,k,kind,int(hit),v['lib_ns'],v['desc_ns'],v['open_ns'],v['create_ns']])
            if k!=-1:seen[k]=('hit'if hit else 'miss',i)
    return result
def run(task,action,seed,ids):
    assert seed>=256 and seed%8==0 and seed<2**30 and action in ('prepare','device')
    build4('audit')
    if task=='run' and action=='device':held=mx.combo.lock()
    data=[]
    for i,h in enumerate(mx.subset(ids)):
        for j,st in enumerate(mx.compilers):
            p=filename(h,st,False)
            if action=='prepare':prepare_files(task,p,seed)
            else:data+=measure(task,p,seed,2*i+j)
    if data:
        save(log4/f'cold{seed}.csv','lib round order base key previous hit lib_ns desc_ns open_ns create_ns',data,task)
        for prev in ['known','new','hit','miss']:
            for hit in [0,1]:
                t=[int(v[-1])/1000 for v in data if v[5]==prev and v[6]==hit]
                if t:print(prev,hit,len(t),*[round(x,2)for x in [min(t),median(t),max(t)]])
if __name__=='__main__':
    task,action,seed,*ids=sys.argv[1:]
    assert task in ('audit','run')
    run(task,action,int(seed),ids)
