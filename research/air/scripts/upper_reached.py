"""Map direct AIR shift identities to original host visits, keeping any motion visible."""
from upper_resolve import *
from collections import defaultdict
import ssa_masks as sm
import whole_device as wd
def points(h):
    if h==wd.g:
        for profile in range(2,6):yield str(profile),1024,wd.r/f'serial-776d-{profile}-0.csv'
        return
    for label in labels[h]:
        for n in (1,256):
            if h==focus:
                path=both.where_early(label,n,'stock');assert both.prepare(label,n)[0]==path.name
            else:path=pdev.dest/pdev.admit(h,label,n)[0]
            yield label,n,path/'cpu.csv'
def check(h):
    g=sm.GraphSSA(h)
    sites=uc.screen(uc.live_graph(paths()[h,'direct'].read_text()))
    desc=[]
    for v,(u,t) in sites.items():
        key=v[1:];src=g.at[key]
        q=g.d[key];mask=q[-1]
        assert q[:3]==['i32','bin','LShr']
        if g.d[mask][1]=='int':amount=g.lit(mask)
        else:
            assert g.d[mask][1:3]==['bin','And']
            amount=g.lit(g.d[mask][3])&g.lit(g.d[mask][4])
        assert amount==16 and src.startswith('b')
        desc.append([h,key,t,src,u])
    return desc
def run(mode):
    out=[];details=[]
    for h in (*labels.keys(),wd.g):
        records=check(h)
        table0={r['shift']:r for r in rows(raw/'sites.csv') if r['stage']=='direct' and r['key']==h}
        assert len(table0)==len(records)
        for label,n,p in points(h):
            count={int(q['block']):int(q['hits']) for q in rows(p)}
            categories=defaultdict(list)
            for _,key,t,b,u in records:
                val=count[int(b[1:])]
                v=table0['%'+key]
                assert v['kind']==t and v['input']==u
                moved=int(v['at']!='%'+b)
                details.append([h,label,n,key,t,b,v['at'],moved,val])
                categories[t].append((val,moved))
            for t,x in categories.items():
                out.append([h,label,n,t,len(x),sum(v>0 for v,mv in x),sum(mv for v,mv in x),
                            sum(v for v,mv in x),sum(v for v,mv in x if not mv),sha(p)])
            if n>1:print(h[:4],label,[(t,len(x),sum(v>0 for v,mv in x),sum(v for v,mv in x)) for t,x in categories.items()])
    save(screens/'reached.csv','hash case groups kind sites reached moved lane_events same_block_events counts',out,mode)
    save(screens/'by-occurrence.csv','hash case groups shift kind original actual moved events',details,mode)
if __name__=='__main__':run(sys.argv[1])
