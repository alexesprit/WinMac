"""Use an old archive with the new producer, without first creating a new PSO."""
from fc_versions import *
def lookup(task,p):
    shape=[0,0,0] if p.stem=='init' else [8,4,1]
    q=variant(p)
    name=p.stem+'-compat'
    folder=home/p.stem
    if task=='run':folder.mkdir(exist_ok=True)
    path=out4/'offline' if p.stem=='init' else out4/p.stem/'pack'
    requested=keys4+[4,5]
    cmd=[runner4,'read',q,path,folder,*shape,*[f'{k}:0'for k in requested]]
    rows4=record(task,name,cmd)
    data=rows(rows4)
    assert len(data)==7
    catalog=path.with_name(path.name+'0.archive')
    files=[rows4,p,q,catalog]
    assert 'open 0'not in (log4/(name+'.log')).read_text()
    ret=[]
    for k,v in zip(requested,data,strict=True):
        hit=int(v['hit'])
        assert int(v['key'])==k and (int(v['error']),int(v['simd']))==((0,32) if hit else (5,0))
        if hit:
            assert k in keys4
            if p.stem=='init':
                z=folder/f'test{k+1}.out';files.append(z)
                assert v['bad']=='0'and z.read_bytes()==(fc/'init'/f'case{k}.out').read_bytes()
        ret.append([p.stem,k,hit,int(v['create_ns']),sha(catalog),sha(q)])
    assets4(task,name,files)
    print(p.stem,sum(r[2]for r in ret),'of 5',int(median(r[3]for r in ret[:5])/1000),'us',flush=True)
    return ret
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run':held=mx.combo.lock()
    cases=[fc/'init.metallib',*[filename(h,'msc',t)for h in mx.subset(ids) for t in range(2)]]
    save(raw/'compat.csv','name key hit ns archive lib',[row for p in cases for row in lookup(task,p)],task)
