"""Evidence tables from the per-API, per-process logs. Host times exclude GPU dispatch."""
from fc_launch import *
from collections import Counter
def pilot(task):
    d=fc/'probe43'
    loc=fc/'init'
    prepare('audit')
    device('audit')
    results=[]
    for kind,sample,where,n,expected in [
        ('v3',logs/'probe4.csv',None,9,0),
        ('device',logs/'make43.csv',d/'build',5,5),
        ('load',logs/'read43.csv',d/'read',9,5),
        ('script',logs/'script43.csv',d/'scripts',5,5),
        ('offline',log4/'test.csv',out4/'test',7,5)]:
        raw=rows(sample)
        assert len(raw)==n and sum(int(r['hit'])for r in raw)==expected
        for r in raw:
            j=int(r['index']);b=int(r['key'])
            if j<expected:
                assert b==j-1 and r['hit']=='1'and r['bad']=='0'
                assert (where/f'test{j}.out').read_bytes()==(loc/f'case{b}.out').read_bytes()
            else:assert r['hit']=='0'and r['error']=='5'
        results.append([kind,n,expected,sha(sample)])
    for log in [logs/'make42.log',log4/'dual.log']:
        assert 'cannot flush' in log.read_text() and 'error (null)' in log.read_text()
    assert all(not list((p).glob('*.archive')) for p in [out4/'dual',fc/'probe42/build'])
    image=out4/'offline0.archive'
    assert (out4/'init.mtl4-json').read_bytes()==(d/'scripts/case3.archive.script').read_bytes()
    check_script(fc/'init.metallib',out4/'init.mtl4-json',[0,0,0],keys4)
    for b in keys4:
        direct=pg.sections(d/'build'/f'case{b}')
        original=pg.sections(loc/f'case{b}')
        assert direct['main']==original['main']
        assert image.read_bytes().count(direct['main'])==(1 if b==-1 else 2)
    save(log4/'pilot.csv','kind requests hits file',results,task)
def timing(task,ids):
    native=[];cost=[];gates=Counter()
    for h in mx.subset(ids):
        for trace in [0,1]:
            runs=rows(loglaunch/f'{h}-{trace}-verify.csv')
            assert len(runs)==80
            for r in runs:
                live,req,sel,hit=map(int,[r[k] for k in ['live','request','selected','hit']])
                mode='base'if req%5==0 else 'matched'if sel%5 else 'missing'if req%5-1==live else 'reject'
                gates[mode]+=1
                assert bool(r['cpu'])==bool(trace)
                if mode=='missing':assert not hit
        for stage in mx.compilers:
            p=filename(h,stage,False)
            prior=rows(folder(p)[1]/'reuse.csv')
            by=lambda tag,i:[r for r in prior if r['kind']==tag and int(r['round'])==i]
            assert {r['code'] for r in by('cross',0)if r['key']!=r['archive']}=={'3'}
            assert all(r['hit']=='0'for r in by('alias',0))
            assert sum(int(r['same_object'])for i in range(1,4)for r in by('keyed',i))==0
            for b in keys4:
                z=out4/p.stem/f'case{b}'
                a=pg.sections(case(p,b));v=pg.sections(z)
                assert all(a[k]==v[k] for k in ['main','prefix','__GPU_METADATA','relocs'])
                blob=file4(p).read_bytes()
                n=blob.count(v['__TEXT'])
                assert n>=1
                native.append([h,stage,b,sha(z.with_suffix('.archive')),len(v['main']),len(v['prefix']),n,
                               *[hashlib.sha256(v[k]).hexdigest()for k in ['main','prefix','__GPU_METADATA']]])
            def col(v,key):return round(median(int(r[key])for r in v)/1000,3)
            x=rows(log4/f'{p.stem}-deploy.csv')[:5]
            first=x[0]
            t=rows(log4/f'{p.stem}-binary.csv')
            fixed=[mx.member(h,stage,b) for b in keys4]
            newbytes=sum(v.stat().st_size for v in fixed)
            cost.append([h,stage,newbytes,p.stat().st_size,file4(p).stat().st_size,file4(p,True).stat().st_size,
                         *[col(by(tag,i),'function_ns')for tag in ['fixed','keyed']for i in [0,1,2,3]],
                         col(t,'create_ns'),col([first],'lib_ns'),col([first],'open_ns'),col([first],'create_ns'),
                         col(x[1:],'create_ns')])
    assert gates==Counter(base=64,matched=48,missing=16,reject=192),gates
    print(gates)
    save(log4/'native.csv','hash stage key archive bytes prefix occurrences main preamble metadata',native,task)
    save(log4/'host-us.csv','hash stage fixed_bytes single_bytes pack_bytes few_bytes fix0 fix1 fix2 fix_reopen key0 key1 key2 key_reopen compile library open first next',cost,task)
    for row in cost:print(*row)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('audit','run')
    pilot(task)
    timing(task,ids)
