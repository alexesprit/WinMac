"""Validate address closure and all paths of a specific shared-memory tile."""
from phase_lds import *
def inspect(h,s):
    head,pre,loop=plan(s)
    g=Graph(s)
    # IDs 0 and 1 are thread position in threadgroup and group position
    # respectively on these two pinned modules.
    assert '!{i32 0, !"air.thread_position_in_threadgroup"' in s
    assert '@lds = internal unnamed_addr addrspace(3) global [1024 x i32]' in s
    assert s.count('addrspace(3)')==97
    body=s.split('define void @main(')[1].split('\n}')[0]
    parts=re.split(r'^([0-9]+):[^\n]*\n',body,flags=re.M)
    nodes={'entry':parts[0].strip('\n').splitlines()[1:]}
    nodes.update({'%'+tag:code.strip('\n').splitlines() for tag,code in zip(parts[1::2],parts[2::2])})
    wg={node:i for i,node in enumerate(n for n,lines in nodes.items() if sync in lines)}
    assert len(wg)==9 and wg[head]==8
    entry=next(iter(wg))
    stores={};loads=[];succ={};conds={}
    for name,lines in nodes.items():
        last=lines[-1]
        assert last.startswith('  br ') or last=='  ret void',last
        succ[name]=re.findall(r'label (%\d+)',last)
        if len(succ[name])==2:conds[name]=last.split()[2].strip(',')
        for line in lines:
            if 'addrspace(3)' not in line:continue
            if 'getelementptr [1024' in line:continue
            m=re.fullmatch(r'  (?:%\d+ = load i32|store i32 %\d+), i32 addrspace\(3\)\* (%\d+), align 4',line)
            assert m,line
            expr=g.node[m[1]]
            assert expr.startswith('getelementptr [1024 x i32], [1024 x i32] addrspace(3)* @lds, i64 0, i64 ')
            ptr=expr.split()[-1]
            if line.startswith('  store'):
                assert name not in stores and name not in wg
                stores[name]=ptr
            else:
                assert name==head and lines.index(sync)<lines.index(line)
                loads.append(ptr)
    assert len(stores)==16 and len(loads)==32
    assert succ[pre]==[head] and {n for n in succ if head in succ[n]}=={pre,head}
    # Walk the region from the first retained barrier to the preheader.
    # Verify no external predecessor can enter this region in the middle.
    region=set()
    def visit(n):
        if n in region:return
        region.add(n)
        if n==pre:return
        assert n!=head and succ[n],n
        for target in succ[n]:visit(target)
    visit(entry)
    assert pre in region and all(n in region for n in stores)
    assert all(t not in region or t==entry for n in succ if n not in region for t in succ[n])
    assert all(nodes[n][-1].startswith('  br ') for n in region)
    assert all(not any(token in l for token in ['@air.write','@air.atomic','@air.simd','atomicrmw','cmpxchg']) for n in region for l in nodes[n])
    # Only integer phis with zero start and an exact constant increment
    # are eligible to contribute to an address or the backedge test.
    steps={}
    for line in loop:
        m=re.fullmatch(r'  (%\d+) = phi i32 \[ 0, '+pre+r' \], \[ (%\d+), '+head+r' \]',line)
        if m:
            step=re.fullmatch(r'add i32 '+m[1]+r', (\d+)',g.node[m[2]])
            assert step
            steps[m[1]]=int(step[1])
    assert sorted(steps.values())==[1,2]
    guards=Counter()
    addrlog=[]
    for lane in range(64):
        @lru_cache(None)
        def val(x,it=0):
            if x.isdigit():return int(x)
            if x in steps:return steps[x]*it
            op=g.node[x]
            if m:=re.fullmatch(r'extractelement <3 x i32> %0, i64 ([01])',op):return (lane%8,lane//8)[int(m[1])]
            if m:=re.fullmatch(r'zext i32 (%\d+) to i64',op):return val(m[1],it)
            if m:=re.fullmatch(r'select i1 (%\d+), i32 (%\d+), i32 0',op):
                assert val(m[1],it)
                return val(m[2],it)
            m=re.fullmatch(r'(lshr exact|shl|add|or|icmp ult|icmp ugt|icmp eq) i(?:32|1) (%?\d+), (%?\d+)',op)
            assert m,(x,op)
            a,b=val(m[2],it),val(m[3],it)
            if m[1]=='lshr exact':assert not a&((1<<b)-1)
            result={'lshr exact':lambda:a>>b,'shl':lambda:a<<b,'add':lambda:a+b,'or':lambda:a|b,
                 'icmp ult':lambda:a<b,'icmp ugt':lambda:a>b,'icmp eq':lambda:a==b}[m[1]]()
            if m[1]=='icmp ult':
                assert result
                guards[x]+=1
            assert 0<=result<2**32
            return result
        active=set()
        @lru_cache(None)
        def paths(n):
            assert n not in active
            if n==pre:return {()}
            active.add(n)
            options=succ[n]
            if any(t in stores for t in options):
                assert len(options)==2 and options[0] in stores and val(conds[n])
                options=options[:1]
            events=([n] if n in stores else ['wg'+str(wg[n])] if n in wg else [])
            answers={tuple(events)+suffix for nxt in options for suffix in paths(nxt)}
            active.remove(n)
            return answers
        order,=paths(entry)
        assert [x for x in order if x.startswith('wg')]==['wg'+str(i) for i in range(8)]
        assert [x for x in order if x.startswith('%')]==list(stores)
        for i,p in enumerate(stores.values()):addrlog.append(['write',lane,-1,i,val(p)])
        assert succ[head][1]==head
        for t in range(4):
            assert val(conds[head],t)==(t==3)
            for i,p in enumerate(loads):addrlog.append(['read',lane,t,i,val(p,t)])
    w=[row for row in addrlog if row[0]=='write']
    r=[row for row in addrlog if row[0]=='read']
    assert sorted(v[-1] for v in w)==list(range(1024))
    assert Counter(v[-1] for v in r)==Counter({i:8 for i in range(1024)})
    owners={v[-1]:v[1] for v in w}
    cross=sum(owners[v[-1]]//32!=v[1]//32 for v in r)
    with (raw/f'phase-{h}-addresses.csv').open('w') as f:
        log=csv.writer(f);log.writerow('kind lane iteration access word'.split());log.writerows(addrlog)
    expect={k for k,v in g.node.items() if re.fullmatch(r'icmp ult i32 %\d+, (4096|1024)',v)}
    assert len(expect)==48 and expect==set(guards)
    assert Counter(guards.values())=={64:16,256:32}
    print(h,'region',len(region),'stores',len(w),'reads',len(r),'cross',cross)
    return expect
if __name__=='__main__':
    for h in [1,2]:inspect(h,text(h,'srv'))
