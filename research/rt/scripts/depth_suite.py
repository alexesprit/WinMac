"""Check the recorded cases against local data. Running missing panels needs Metal."""
from span_time import *
configs=[(g,32,list(profiles)),(g,33,list(extra)),(g,1024,'base short b1 b4 curve high high2 full mix mid2 units short2 tiny'.split()),(other,1024,'base short high full mix curve'.split())]
def audit_panel(line,mode):
    tag,h,case,plan,priv,order,num,n,*kinds=line.split()
    if mode=='run' and not (samples/tag).exists():job(line)
    values=score(tag,'audit')
    assert [r[8] for r in values]==kinds
    assert all(r[1].startswith(h) and r[2]==case and r[7]==plan and str(r[4])==priv and r[5]==order and str(r[6])==num and str(r[13])==n for r in values)
    assert all(r[9]==10 and not r[12] for r in values)
    times=[]
    if plan.endswith(('t','layers')):
        times=stages(tag,'audit' if (stats/tag/'stages.csv').exists() else mode)
    if plan=='span6layers':
        assert len(set(r[-2] for r in values if r[8]!='msc'))==1
        assert len(set(sha(p) for p in (samples/tag).glob('*.records')))==1
    return values,times
def suite(mode):
    for h,n,c in configs:batch('audit',h,n,c)
    rr=[];tt=[]
    for line in Path(__file__).with_name('depth_cases.txt').read_text().splitlines():
        result,clocks=audit_panel(line,mode);rr+=result;tt+=clocks
    for kind,v in [('scores',rr),('stages',tt)]:
        hdr=(stats/'clock-short'/(kind+'.csv')).read_text().splitlines()[0].replace(',',' ')
        store_table(stats/('panel-'+kind+'.csv'),hdr,v,mode)
    print(len(rr),'build runs',sum(v[9] for v in rr),'images',sum(v[13] for v in rr),'timings',len(tt),'with stage data')
if __name__=='__main__':
    if sys.argv[1]=='cpu':
        build()
        for h,n,c in configs:batch('run',h,n,c)
    else:suite(sys.argv[1])
