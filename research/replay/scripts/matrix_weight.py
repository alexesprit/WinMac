"""Separate observed attributed time from standalone inferred work.
No mixing event buckets, grid samples and parameter samples as if synchronized.
"""
from matrix_inputs import *
def scope(task):
    ids=rows(raw/'coverage.csv')
    others=[[r['hash']for r in ids if r['program'].startswith(p)]for p in ('CS_Gather_Classified','CS_RaytracingResolve')]
    assert [len(h)for h in others]==[32,1000]
    pools=dict(tile=programs,vector=vectors,gather=others[0],resolve=others[1])
    pools.update({h[:4]:[h]for h in programs+vectors})
    known={r['hash']for r in ids}
    opening=[];dock=[];inputs=[raw/'coverage.csv',abc/'profile.py',abc/'report.md',abc/'live-checks.csv',abc/'frequency.csv',scale/'digest.py']
    for k in 'ABC':
        path=abc/(k+'profile-gpu.csv');inputs.append(path)
        t=[r for r in rows(path) if int(r['from'])>=1350]
        assert all(r['hash']in known and int(r['to'])>int(r['from'])for r in t)
        windows=sorted({(int(r['from']),int(r['to']))for r in t})
        assert all(b==c for (_,b),(c,_)in zip(windows,windows[1:]))
        total=math.fsum(float(r['ms'])for r in t)
        for name,keys in pools.items():
            subset=[r for r in t if r['hash']in keys]
            ms=math.fsum(float(r['ms'])for r in subset);count=sum(int(r['dispatches'])for r in subset)
            seen={(r['from'],r['to'])for r in subset}
            opening.append([k,name,windows[0][0],windows[-1][1],len(windows),len(seen),count,
                ms,total,fraction(ms,total),fraction(1000*ms,count)])
            if len(keys)>1:print('profile',k,name,round(100*ms/total,2))
    save(raw/'matrix-opening.csv','profile category start end periods observed calls ms all_ms share us_per_call',opening,task)
    # These 20 frame averages use the scale study's own phase. MatMul-only
    # labels are verified. Do not charge mixed vector encoders to a single hash.
    for name in ('lo','mid','hi'):
        path=scale/(name+'-times.csv');inputs.append(path)
        t=[r for r in rows(path) if 22<=int(r['frame'])<=41 and r['family']not in ('AS','render')]
        total=math.fsum(float(r['us'])for r in t)
        for r in t:
            assert (r['family']in ('MatMul','SmallMatMul'))==(r['first']in programs)
            if r['first']in programs:assert r['switches']=='1'
        for i,h in enumerate(programs+vectors):
            a=[r for r in t if r['first']==h and r['switches']=='1']
            x=sum(float(r['us'])for r in a);c=sum(int(r['calls'])for r in a)
            if i<3:assert c==[15,33,33][i]*20
            dock.append([name,h,'tile'if i<3 else 'vector_partial',len(a),c/20,x/20,total/20,fraction(x,total)])
        tile=sum(q[5]for q in dock[-6:-3]);print(name,round(tile,1),round(2000*tile/total,2))
    save(raw/'matrix-dock.csv','size hash category spans calls_mean us_mean attributed_mean share',dock,task)
    save(raw/'matrix-provenance.csv','file sha',[[str(p),sha(p)]for p in inputs],task)
def weights(task,label):
    freq,frames=workload(task)
    other={tuple(int(r[s])for s in 'shader m k n slice'.split()):int(r['samples'])for r in rows(abc/'live-checks.csv')}
    # Two sample series with different distributions. Never interpret as frame times.
    assert set(other)<=set(freq) and sum(other.values())==2128
    trials=rows(raw/label/'rates.csv')
    rates={(tuple(int(r[x])for x in 'h m k n s'.split()),r['variant']):float(r['us'])for r in trials}
    methods=list(dict.fromkeys(r['variant']for r in trials))
    result=[]
    for source,values in [('params',freq),('checks',other)]:
        for h in ('all','f842','wide','narrow','e457','0709'):
            spec=[q for q in values if h in ('all',programs[q[0]][:4]) or (q[0]==0 and h==('wide'if q[3]==128 else 'narrow'))]
            count=sum(values[q]for q in spec)
            mac=sum(values[q]*math.prod(q[1:4])for q in spec)
            for v in methods:
                ms=lambda f:math.fsum(values[q]*rates[q,f]for q in spec)*.001
                wins=lambda f:sum(values[q]for q in spec if rates[q,v]<rates[q,f])
                result.append([source,h,len(spec),count,mac,v,ms(v),fraction(ms(v),ms('fp16')),wins('fp16'),wins('mxwin')])
                if h=='all'and v in ('fp16','sgrev','sgblock','mxwin','mp16','mpstep'):print(source,v,round(ms(v),3),wins('fp16'),wins('mxwin'))
    save(raw/(label+'-weights.csv'),'series subset shapes dispatches mac variant ms ratio wins_fp16 wins_direct',result,task)
if __name__=='__main__':
    task,label=sys.argv[1:];locations(task)
    scope(task);weights(task,label)
