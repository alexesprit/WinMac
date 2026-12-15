"""Check manifest joins, typed fields, repeated read plans and native conclusions."""
from corpus_native import *
def verify(task):
    data=[]
    fresh=Counter()
    hot={r['hash']:r['name'] for r in rows(root/'rt/artifacts/hot.csv')}
    for a,b,c,d,e,f in zip(census(),*[rows(record/(p+'.csv')) for p in ('programs','plan','libraries','texts','msc-inventory')],strict=True):
        h=a['hash']
        assert all(r['hash']==h for r in (b,c,d,e,f))
        assert b['dxil']==c['dxil'] and c['source']==d['source'] and d['air']==e['bitcode'] and e['text']==f['ir']
        assert f['load']==e['loads']
        if d['source']=='MSC':
            info=(record/(h+'.msc')).read_text()
            assert 'family=1010 flags=0x696 ' in info
        assert int(f['loads1ptr'])==int(f['volatile'])==int(f['invariant'])==0
        assert int(f['load'])==sum(int(v) for k,v in f.items() if k.startswith('loads'))
        assert sum(int(v) for k,v in f.items() if 'exact' in k)==0
        assert int(f['tree1value'])==int(f['tree1ptr'])==0
        fresh['MSC' if c['source']=='MSC' else 'reused']+=1
        if h in hot:
            prev=root/'rt/artifacts'/(h+'.dxil')
            if not prev.exists():prev=prev.parent/'series'/prev.name
            data.append([h,hot[h],sha(prev),b['dxil'],int(sha(prev)==b['dxil']),int(float(a['touch'])>0)])
    write(record/'hot.csv','hash name profile plain matched touched',data,task)
    print(fresh,'prior hot profile differences',[q[0] for q in data if not q[-2]])
    values=[]
    for arm in ('control','direct','msc'):
        t=rows(record/(arm+'-inventory.csv'))
        for k in fields:
            a=[int(q[k]) for q in t]
            if sum(a):values.append([arm,k,len(a),sum(x>0 for x in a),sum(a)])
    write(record/'summary.csv','arm field total programs count',values,task)
def summarize(task):
    groups=defaultdict(list)
    for label in ('pilot','others'):
        ir=rows(reports/(label+'.csv'))
        native=rows(reports/(label+'-native.csv'))
        for a,b in zip(ir,native,strict=True):
            assert a['hash']==b['hash'] and a['tag']==b['tag'] and a['lib']==b['library']
            groups[b['tag']].append(b)
    result=[]
    for tag in groups:
        z=groups[tag]
        exact=[r for r in z if all(int(r[x]) for x in ('same_main','same_pre','same_md','same_reloc'))]
        result.append([tag,len(z),sum(int(r['delta_loads']) for r in z),sum(int(r['same_main']) for r in z),
                       len(exact),sum(int(r['delta_loads']) for r in exact),' '.join(r['hash'] for r in z if r not in exact)])
        print(result[-1])
    write(reports/'summary.csv','tag total delta same_main same_all delta_same changed',result,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    verify(task);summarize(task)
