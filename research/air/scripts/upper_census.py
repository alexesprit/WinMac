"""Measure actual pressure exposure before applying the upper-half experiment."""
import sys,csv,re
from pathlib import Path
from collections import defaultdict,Counter
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'msc/scripts'))
from live_ir import live_graph,entries,save,rows,sha,var,focus
folder=base/'air/raw/upper'
def paths():
    for k,f,s,p in entries():
        if s!='dxil':yield k,f,s,p
shift=re.compile('lshr i32 ('+var+'), 16$')
device=re.compile(r'load i32, i32 addrspace\(1\)\* ('+var+r'), align (\d+)(?:, .*)?$')
def category(g,k,u):
    others=g.users[u]-{k}
    if not others:return 'sole'
    low={f'trunc i32 {u} to i16',f'and i32 {u}, 65535'}
    if all(g.s[v] in low for v in others):return 'split'
    return 'shared'
def screen(g):
    return {k:(u,category(g,k,u)) for k,rhs in g.s.items() if (match:=shift.fullmatch(rhs))
            and (u:=match[1]) and device.fullmatch(g.s.get(u,''))}
def peaks(g,sites):
    # Track both load operands and extracted words. Multiple simultaneous
    # names may be eliminated or packed by Apple's compiler.
    bykind={t:set() for t in ('sole','split','shared')}
    for k,(v,t) in sites.items():bykind[t].update([k,v])
    classified={};sizes={t:0 for t in bykind}
    for t,vs in bykind.items():
        for v in vs:
            assert v not in classified or classified[v]==t
            classified[v]=t
    high=dict(sizes);peak=0;block=''
    for b,lines in g.lines.items():
        live=g.liveout[b].copy()
        count=Counter(classified[k] for k in live if k in classified)
        for t in high:high[t]=max(high[t],count[t])
        if sum(count.values())>peak:peak=sum(count.values());block=b
        for k in reversed(lines):
            if k in g.phi:continue
            if k in live:
                live.remove(k)
                if k in classified:count[classified[k]]-=1
            for u in g.inputs[k]:
                if u not in live:
                    live.add(u)
                    if u in classified:count[classified[u]]+=1
            for t in high:high[t]=max(high[t],count[t])
            if sum(count.values())>peak:peak=sum(count.values());block=b
        assert live-(g.phi.intersection(lines))==g.livein[b]
    return [*high.values(),peak,block]
def describe(k,f,s,p,source):
    g=live_graph(source);sites=screen(g)
    tally=Counter(t for u,t in sites.values())
    lines=[]
    for v,(u,t) in sites.items():
        q=device.fullmatch(g.s[u]);dest=sorted(g.users[v])
        uses=Counter(g.s[w].split()[0] for w in dest)
        lines.append([k,f,s,v,u,t,q[2],g.block[u],g.block[v],len(g.users[u]),len(dest),
                      int(any(g.block[w]!=g.block[v] for w in dest)),','.join(f'{j}={n}' for j,n in sorted(uses.items()))])
    row=[k,f,s,sum(shift.fullmatch(v) is not None for v in g.s.values()),len(sites),
         *[tally[t] for t in ('sole','split','shared')],*peaks(g,sites),sha(p)]
    return row,lines
def run(mode):
    out=[];sites=[]
    for k,f,s,p in paths():
        row,detail=describe(k,f,s,p,p.read_text())
        out.append(row);sites.extend(detail)
        if mode=='run':print(*row[:-1],flush=True)
    save(folder/'census.csv','key family stage shifts device sole split shared peak_sole peak_split peak_shared peak block ir',out,mode)
    save(folder/'sites.csv','key family stage shift input kind align read at users uses leaves operations',sites,mode)
    for family,stage in sorted({tuple(z[1:3]) for z in out}):
        keep=[z for z in out if z[1:3]==[family,stage]]
        print(family,stage,len(keep),[sum(q[j] for q in keep) for j in range(3,8)],
              'programs',sum(q[5]>0 for q in keep),'max',*[max(q[j] for q in keep) for j in range(8,12)])
if __name__=='__main__':run(sys.argv[1])
