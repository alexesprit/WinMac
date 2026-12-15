"""Combine paired controls and compare anchored windows to the pinned AGX decoder."""
from literal_codec import *
sys.path.insert(0,str(a/'tools/m5-agx-decoder'))
import isadb
census=raw/'census'
def classify(buf,off):
    try:
        rec,n=isadb.decode_one(buf,off)
        return [rec['mnemonic'],n]
    except ValueError:
        return ['unknown',0]
def summary(task):
    groups=rows(census/'reuse.csv')+rows(census/'new-scores.csv')
    window=rows(census/'reuse-sites.csv')+rows(census/'new-sites.csv')
    plans={v['hash']:v for v in rows(census/'plan.csv')}
    assert len(groups)==len(plans)==770 and len({v['lib'] for v in groups})==764
    data=[];seen={};wide=[];scope={}
    for v in groups:
        p=plans[v['hash']]
        old,text,nr,tb,loads,atom,actual=map(int,[v['baseline'],v['prediction'],v['reads'],p['buffer'],v['loads'],v['atomic'],v['observed']])
        pred=int(bool(loads and (nr or tb or atom)))
        assert pred==actual and int(v['other'])==0
        name='reuse' if p['reuse']=='1' else 'new'
        seen[v['lib']]=v
        data.append([v['hash'],v['lib'],name,loads,nr,tb,atom,old,text,pred,actual,v['count']])
    assert sum(int(v['count']) for v in groups)==len(window)
    for r in window:
        p=plans[r['hash']]
        assert r['kind']=='204' and r['name']=='_agc.const_sampler_heap_index_807bff0000002000_0000000000000000'
        if p['lib'] not in scope:
            f=root/p['path']
            scope[p['lib']]=Path(str(f)+'.archive.bin').read_bytes()
        b=scope[p['lib']]
        off=int(r['relative']);assert b[off:off+8].hex()==r['window']
        w=readword(b,off)
        wide.append([r['hash'],p['lib'],off,r['window'],hex(w&~mask),decode(w),*classify(b,off)])
    print('corpus',len(groups),len(seen),'positive',len(scope),'references',len(wide))
    print('public',Counter(tuple(q[-2:]) for q in wide))
    print('site values',Counter(q[5] for q in wide),len({q[4] for q in wide}))
    print('scores',Counter((q[2],q[7],q[8],q[9]) for q in data))
    save(census/'combined.csv','hash lib group loads reads buffer atomic first second third observed sites',data,task)
    save(census/'windows.csv','hash lib offset bytes fixed number upstream length',wide,task)
    result=[]
    for op,v in [*basis(),*trial(),*((o,k) for o,k in pilot() if o in anchors and k>=0x10000)]:
        z=from_case(op,v);pc=anchors[op];b=z['main']
        w=readword(b,pc)
        assert w&~mask==field(op) and decode(w)==v
        result.append([op,v,pc,b[pc:pc+8].hex(),hex(w&~mask),decode(w),*classify(b,pc)])
    save(reports/'decoder.csv','op value pc window fixed decoded upstream length',result,task)
    print('decoder',sha(Path(isadb.__file__)),Counter(tuple(q[-2:]) for q in result))
def controls():
    for k,n in [('atomic',54),('buffer',24)]:
        r=rows(results/(k+'.csv'));assert len(r)==n
        for q in r:
            pred=q['way']!='slot' and (q['op'] not in ('write','none')) and q.get('view')!='raw'
            assert int(q['count'])==pred
            if pred:
                ref,=json.loads(q['records'])
                assert ref[1:3]==[204,'_agc.const_sampler_heap_index_807bff0000002000_0000000000000000']
    links=rows(results/'link.csv')
    assert len(links)==342 and len({r['fixed'] for r in links})==15
    assert all(r['outcome']==('source' if r['mode']=='number' else 'other-live') for r in links)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    controls();summary(task)
