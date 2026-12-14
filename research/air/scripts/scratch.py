"""Partition paired lockstep votes. Fail closed on unfamiliar CFG or memory forms."""
from passes import *
import re,collections
bar='  call void @air.wg.barrier(i32 2, i32 1)'
def partition(ll,variant):
    lines=ll.splitlines()
    labels={}
    for i,l in enumerate(lines):
        m=re.match(r'^([\w.]+):',l)
        if m:labels[m[1]]=i
    def successors(i):
        l=lines[i]
        if l.startswith('  br '):
            tos=re.findall(r'label %([\w.]+)',l)
            assert len(tos)==(2 if 'br i1' in l else 1)
            return [labels[t] for t in tos]
        if l.startswith('  ret '):return []
        assert not l.startswith(('  switch ','  unreachable','  indirectbr ','}'))
        return [i+1]
    decl=next(i for i,l in enumerate(lines) if l.startswith('@lockstep = '))
    assert '[2 x i32] undef' in lines[decl]
    starts=[i for i,l in enumerate(lines) if '* @lockstep, i64 0, i64 %' in l]
    sites={}
    for i in starts:
        assert '= getelementptr [2 x i32]' in lines[i]
        ptr=lines[i].split()[0]
        assert lines[i+1].startswith('  store i32 ') and lines[i+1].endswith('addrspace(3)* '+ptr+', align 4')
        assert len(re.findall(re.escape(ptr)+r'(?![\w.])',ll))==2
        assert lines[i+2]==bar
        j=lines.index(bar,i+3)
        assert j-i in (5,6)
        for l in lines[i+3:j]:
            assert ('= load i32' in l and '@lockstep,' in l) or any(s in l for s in ['= and i32','= or i32'])
        sites[i]=j
    assert sum(l.count('@lockstep') for l in lines)==1+sum(l.count('@lockstep') for i,j in sites.items() for l in lines[i:j])
    # Graph edges connect a read and a possible next write before another
    # retained rendezvous. Retain the trailing barrier for self-edges.
    edges=collections.defaultdict(set)
    for i,j in sites.items():
        seen=set();todo=[j+1]
        while todo:
            n=todo.pop()
            if n in seen or lines[n]==bar:continue
            seen.add(n)
            if n in sites:edges[i].add(n)
            todo.extend(successors(n))
    colors={};keep=set()
    for i in starts:
        if i in edges[i]:keep.add(i)
        used={c for t,c in colors.items() if t in edges[i] or i in edges[t]}
        colors[i]=next(c for c in range(len(starts)) if c not in used)
    if variant=='unique':colors=dict(zip(starts,range(len(starts))))
    if variant=='single':
        keep.update(i for i in starts if edges[i])
        colors=dict.fromkeys(starts,0)
    if variant=='storage':keep.update(starts)
    for i,j in sites.items():
        for t in range(i,j):
            lines[t]=lines[t].replace('@lockstep','@vote'+str(colors[i]))
        if i not in keep:lines[j]=''
    lines[decl]='\n'.join(lines[decl].replace('@lockstep','@vote'+str(c)) for c in sorted(set(colors.values())))
    print(variant,'sites',len(starts),'slots',len(set(colors.values())),'keep',len(keep),'edges',sum(map(len,edges.values())))
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    src=sys.argv[1]
    for mode in sys.argv[2:]:
        ll=partition(Path(src+'-typed.original.ll').read_text(),mode)
        write(src,src+'-'+mode,'verify',ll)
