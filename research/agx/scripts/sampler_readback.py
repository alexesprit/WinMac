"""Compare the saved prediction with archived symbols. Keep the reused and new populations distinct."""
from sampler_census import *
from collections import Counter
target=b'_agc.const_sampler_heap_index_807bff0000002000_0000000000000000'
def revised(task):
    data=[]
    for q in rows(logs/'plan.csv'):
        h=q['hash']
        pats=re.findall(r'call [^@\n]*@air\.(atomic_[\w]+_explicit_texture_[\w]+)',(local/(h+'.ll')).read_text())
        pred=int(bool(int(q['loads']) and (int(q['prediction']) or pats)))
        data.append([h,q['reuse'],q['prediction'],len(pats),pred])
    print('revised',Counter((r[1],r[2],r[4]) for r in data))
    write(logs/'second.csv','hash reuse baseline atomic prediction',data,task)
def assess(task,subset):
    by={q['hash']:q for q in rows(logs/'second.csv')}
    data=[];sites=[];failed=set()
    if subset=='new':
        failed={v['hash'] for v in rows(logs/'refusals.csv')}
    for q in rows(logs/'plan.csv'):
        if (int(q['reuse'])==1)!=(subset=='reuse'):continue
        f=root/q['path']
        if f.stem in failed:continue
        h=q['hash'];z=by[h]
        assert sha(f)==q['lib']
        obj=lp.ac.u.native_path(f).with_suffix('.obj')
        info=lp.ac.u.info(obj)
        archive=Path(str(f)+'.archive')
        assert archive.read_bytes().count(info['obj'])==1
        matches=0
        for pc,kind,sym in info['relocs']:
            matches+=int((kind,sym)==(204,target))
            body=info['__TEXT'][pc:pc+8]
            sites.append([h,q['lib'],pc,pc-len(info['prefix']),kind,sym.decode() if type(sym)==bytes else sym,body.hex()])
        observed=int(matches!=0)
        data.append([h,q['lib'],sha(archive),sha(obj),len(info['main']),len(info['prefix']),q['loads'],
                     sum(int(q[k]) for k in ['d2','array','d3']),int(z['atomic']),int(q['prediction']),
                     int(z['prediction']),observed,matches,len(info['relocs'])-matches])
    print(subset,len(data),'sites',len(sites),'target',sum(q[-2] for q in data))
    print('results',Counter(tuple(q[9:12]) for q in data))
    print('distinct',Counter(tuple(q[9:12]) for q in {r[1]:r for r in data}.values()))
    print('misses',[(q[0],q[6:]) for q in data if q[10]!=q[11]][:15])
    print('signatures',Counter((q[-3],q[-2]) for q in sites).most_common(5))
    print('windows',Counter(q[-1] for q in sites).most_common(4))
    write(logs/('reuse.csv' if subset=='reuse' else 'new-scores.csv'),'hash lib archive object bytes pre loads reads atomic baseline prediction observed count other',data,task)
    write(logs/(subset+'-sites.csv'),'hash lib offset relative kind name window',sites,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='second':revised(task)
        else:
            assert step in ('reuse','new')
            assess(task,step)
