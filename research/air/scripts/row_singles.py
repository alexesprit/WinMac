"""Separate individual invariant placements using the prior distance anchors."""
from row_plan import *
import distance,copy
variants=['h0','h1','h2','h3','h4','h01','h234']
def isolate(text):
    src=Plan(text)
    def select(key):
        part=copy.copy(src)
        part.plans=[src.plans[int(i)] for i in key[1:]]
        return part('hoist')
    return select
def landmarks(task):
    keys=['control','wide','hoist','flat','joint']
    comps=[];anchors=[];blocks=[]
    for which in sources:
        d={}
        text=sources[which].with_suffix('.ll').read_text()
        for i,z in enumerate(Plan(text).plans):
            blocks.append([which,i,z['pre'],z['head'],z['b'],z['v'][2],z['out'],z['latch']])
        for tag in keys+(variants if which=='intact' else []):
            p=destination(which,tag)
            a=ac.u.info(ac.u.native_path(p).with_suffix('.obj'))
            matches=[]
            for key,b in d.items():
                if a['main']==b['main']:
                    diffs=[k for k in a if k!='obj' and a[k]!=b[k]]
                    assert not set(diffs)-{'__GPU_STATS_MD'}
                    matches.append(key)
            d[tag]=a
            body=a['main']
            distances=[(pc,pc-end,body[pc]&127,body[end:end+8].hex()) for pc,end in distance.offsets(body) if end<pc]
            assert len(distances)==31 and all(0<n<=pc and op==94 for pc,n,op,_ in distances)
            if tag=='control':old=distances
            changes=[]
            for i,((pc,n,op,tip),(pc0,n0,op0,tip0)) in enumerate(zip(distances,old)):
                anchors.append([which,tag,i,pc,n,pc-n,tip,n-n0,int(tip0==tip)])
                if n!=n0:changes.append([i,n-n0])
            comps.append([which,tag,len(body)-len(d['control']['main']),len(a['prefix']),len(a['relocs']),
                          ','.join(matches),json.dumps(changes),hashlib.sha256(body).hexdigest()])
            print(which,tag,comps[-1][2],matches,changes,flush=True)
    save(notes/'sites.csv','which idx pre head body count merge back',blocks,task)
    save(notes/'anchors.csv','which tag ordinal pc distance target head change equal_tip',anchors,task)
    save(notes/'groups.csv','which tag delta prefix relocs matches changes main',comps,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for action in steps:
        if action=='compare':landmarks(task);continue
        fn=FunctionType(table.__code__,dict(globals(),sources={'intact':sources['intact']}))
        fn(task,action,variants,isolate,'singles')
