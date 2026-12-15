"""One manual cut in 9a6e. Move only pure entry arithmetic and immutable
address-space-2 table reads whose uses are dominated by the shading successor.
"""
from resolve_time import *
from collections import defaultdict
def number(src,msc):
    # Naming all originally numeric values makes lexical order irrelevant.
    assert '%study.' not in src
    src=re.sub(r'%(\d+)\b',r'%study.\1',src)
    src=re.sub(r'^(\d+):',r'study.\1:',src,flags=re.M)
    if msc:
        src,n=re.subn(r'^(define void @main\([^\n]+\{\n)',r'\1study.9:\n',src,flags=re.M)
        assert n==1
    return src
def later(stage,flavor='delay'):
    msc=stage=='msc'
    src=number(code(stage),msc)
    cut='study.1981' if msc else 'b78';start='study.9' if msc else 'b0'
    entry='study.1954' if msc else 'b77'
    ls=src.splitlines();block=None
    pos={};edges={};users=defaultdict(list);defs={};loc={}
    for i,orig in enumerate(ls):
        line=orig.partition(';')[0].rstrip()
        if line=='}':block=None
        if line.endswith(':'):
            block=line[:-1];pos[block]=i;continue
        if block is None:continue
        if line.startswith('  switch '):
            j=i
            while ls[j].strip()!=']':j+=1
            edges[block]=re.findall(r'label %([.\w]+)',' '.join(ls[i:j]))
        if line.startswith('  br '):edges[block]=re.findall(r'label %([.\w]+)',line)
        if line=='  ret void' or line=='  unreachable':edges[block]=[]
        loc[i]=block
        if m:=re.match(r'^  (%[\w.]+) = (.*)',line):
            if block==start:defs[m[1]]=(i,m[2])
            line=m[2]
        for token in re.findall(r'%[\w.]+',line):users[token].append(i)
    assert set(edges)==set(pos) and edges[entry][-1]==cut
    def reachable(block,skip=None):
        seen=set();q=[block]
        while q:
            k=q.pop()
            if k==skip or k in seen:continue
            seen.add(k);q.extend(edges[k])
        return seen
    assert len(reachable(start))==len(edges)
    dominated=set(edges)-reachable(start,cut)
    assert {k for k,d in edges.items() if cut in d}=={entry}
    assert cut not in set.union(*(reachable(z) for z in edges[cut]))
    assert 'phi ' not in ls[pos[cut]+1]
    move=set()
    safe_ops=set('bitcast getelementptr extractelement extractvalue add mul lshr shl icmp select and or zext trunc'.split())
    for name,(i,expr) in reversed(list(defs.items())):
        # No calls, dynamic writes, other address spaces, volatile loads or atomics.
        if expr.startswith('load '):
            if 'volatile' in expr or 'atomic' in expr or not re.search(r', .*addrspace\(2\)\* %[\w.]+, align \d+$',expr):continue
        elif expr.split()[0] not in safe_ops:continue
        if users[name] and all(loc[j] in dominated or j in move for j in users[name]):move.add(i)
    if flavor=='rename':move.clear()
    if flavor=='loads':move={i for i in move if ' = load ' in ls[i] and all(loc[j] in dominated for j in users[ls[i].split()[0]])}
    assert flavor in ['rename','delay','loads']
    counts=Counter(ls[i].split()[2] for i in move)
    print(stage,flavor,'dominated',len(dominated),len(edges),'entry',len(defs),'moved',len(move),counts,flush=True)
    with (rr/(stage+'-'+flavor+'-moved.txt')).open('w') as out:
        for i in sorted(move):out.write(ls[i]+'\n')
    result=[]
    for i,line in enumerate(ls):
        if i not in move:result.append(line)
        if i==pos[cut]:result.extend(ls[j] for j in sorted(move))
    assert Counter(ls)==Counter(result)
    return '\n'.join(result)+'\n'
def prepare_delays():
    for stage in stages:
        for key in ('rename','delay','loads'):emit(stage,later(stage,key),ob/(stage+'-'+key))
def delay_jobs(stage):
    return [(stage,'original',paths[stage])]+[(stage,k,ob/(stage+'-'+k+'.metallib')) for k in ('rename','delay','loads')]
def summarize_delay(tag):
    summary=timings(tag)
    row={z[3]:z for z in summary}
    assert row['rename'][-1]==row['original'][-1]
    print('byte-identical to original',*[k for k,z in row.items() if z[-1]==row['original'][-1]])
    return row
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare_delays()
    if sys.argv[1] in ('run','audit'):
        for m in map(int,sys.argv[2:]):
            for stage in stages:
                for side in ('fwd','rev'):
                    tag='delay-'+stage+'-'+str(m)+'-'+side
                    if sys.argv[1]=='run':measure(tag,m,delay_jobs(stage)[::1 if side=='fwd' else -1])
                    summarize_delay(tag)
