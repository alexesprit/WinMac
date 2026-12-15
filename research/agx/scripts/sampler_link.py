"""Cross stored number vs external symbol using compiler words and two live sampler states."""
from sampler_active import *
def setups():
    catalog=list(pairs())+list(cases_many())
    compiled=rows(results/'many-sites.csv')
    donors={int(v['bits'],16):v['key'] for v in compiled}
    seen=set()
    for layout,way,tags,key in catalog:
        vals=list(sites(key,tags))
        assert sorted(v[4] for v in vals)==list(range(len(set(tags))))
        if key.startswith('many-'):assert all(v[4]+v[6]==len(tags)-1 for v in vals)
        for src in vals:
            for dst in vals:
                if src[4]==dst[4]:continue
                fixed=int(src[3],16)
                word=fixed|encode(dst[4])
                if word not in donors:continue
                pattern=(fixed,src[4],dst[4])
                if pattern in seen:continue
                seen.add(pattern)
                yield layout,way,tags,key,src,dst,donors[word]

def run_change(task,index,job,mode):
    l,w,tags,key,src,dst,donor=job
    p,q=src[1],dst[1];old,new=src[5],dst[5]
    z=pp.info(samples/(key+'.obj'))
    _,n,loc,names=coordinates(z)
    assert n==len(set(tags))
    pc,k,pos=loc[p];i=loc[q][1]
    assert src[2]==pc and k!=i and max(i,k)<256
    orig=z['obj'];out=bytearray(orig)
    assert orig.count(z['__TEXT'])==1
    offset=orig.index(z['__TEXT'])+pc
    before=readword(z['__TEXT'],pc)
    after=(before&~mask)|encode(dst[4])
    assert decode(before)==src[4] and before!=after
    alt=pp.info(samples/(donor+'.obj'))
    assert after in [readword(alt['__TEXT'],a) for a,_,_ in alt['relocs']]
    assert (before^after)<(1<<16) and (before^after)&255==0
    if mode in ('number','both'):out[offset:offset+8]=after.to_bytes(8,'little')
    if mode in ('name','both'):out[pos]=i
    original=(samples/(key+'.archive')).read_bytes()
    assert original.count(orig)==1
    want=original.replace(orig,out)
    ref=exact([tags[0],'rn',*tags[1:]],[17,-23,-11,28,35,-20,22,-40,53][:len(tags)+1])
    tags2=[new if x==old else x for x in tags]
    changed=exact([tags2[0],'rn',*tags2[1:]],[17,-23,-11,28,35,-20,22,-40,53][:len(tags)+1])
    assert changed!=ref
    tag=f'link-{index:03d}-{mode}'
    summary,got=restore(task,tag,mode,original,want,samples/(key+'.metal'),mixed_host(l,w))
    assert summary[2]==1+(mode=='both')
    outcome='source' if got==ref else 'other-live' if got==changed else 'unexpected'
    return [tag,key,donor,p,q,src[3],src[4],dst[4],old,new,*summary,outcome]
def execute_changes(task):
    data=[]
    for j,job in enumerate(setups()):
        for mode in ['number','name','both']:
            data.append(run_change(task,j,job,mode))
        print(j,job[3],*[x[-1] for x in data[-3:]],flush=True)
    save(results/'link.csv','key src donor from_rec to_rec fixed before after old new mode archive changes result outcome',data,task)
    print(Counter((q[10],q[-1]) for q in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    execute_changes(task)
