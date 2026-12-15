"""Paired backward and forward candidate landmarks, never a full linear disassembly."""
from cohort import *
from distance import offsets
from bisect import bisect_left
from collections import Counter
import inspect
# Preserve the old reader's exact single-architecture assertion in each copy.
def reader(target):
    text=inspect.getsource(info)
    assert text.count('(GPU_CPU,355,1)')==1 and target in (339,355)
    impl={}
    exec(text.replace('(GPU_CPU,355,1)',f'(GPU_CPU,{target},1)'),info.__globals__,impl)
    return impl['info']
g17g=reader(339)
def edge(raw):
    return [(s,t) for s,t in offsets(raw) if 0<=t<len(raw)]
def match(u,v):
    # Compare the non-displacement bits in the empirical 10-byte layouts.
    return u[0]&127==v[0]&127 and u[1]&128==v[1]&128 and u[2]&21==v[2]&21 and u[3]&239==v[3]&239 and u[4]&224==v[4]&224 and u[5:]==v[5:]
def trim(x,y):
    n=min(len(x),len(y))
    left=next((i for i in range(n) if x[i]!=y[i]),n)
    right=next((i for i in range(n-left) if x[-i-1]!=y[-i-1]),n-left)
    return left,right
def align(key,x,y):
    A=edge(x);B=edge(y)
    if x==y:return 'exact',len(A),len(B),[],[]
    if len(A)!=len(B):return 'count',len(A),len(B),[],[]
    if not all(match(x[i:i+10],y[j:j+10]) for (i,t),(j,u) in zip(A,B)):
        return 'control',len(A),len(B),[],[]
    ends=[p for p,_ in A]+[len(x)]
    ends2=[p for p,_ in B]+[len(y)]
    changes=[];checks=[];lo=lt=0
    for k,(i,j) in enumerate(zip(ends,ends2)):
        assert i>=lo and j>=lt
        if x[lo:i]!=y[lt:j]:
            before=x[lo:i];after=y[lt:j]
            l,r0=trim(before,after)
            changes.append([key,k,lo+l,i-r0,lt+l,j-r0,i-lo,j-lt])
        lo=i+10;lt=j+10
    for k,((i,t),(j,u)) in enumerate(zip(A,B)):
        shift=(u-j)-(t-i)
        target=bisect_left(ends,t);target2=bisect_left(ends2,u)
        a0=ends[target]-t;b0=ends2[target2]-u
        a1=t-(ends[target-1] if target else 0);b1=u-(ends2[target2-1] if target2 else 0)
        if shift or target!=target2 or (a0!=b0 and a1!=b1):
            # Compare a 16-byte target window, clipped at main end. Keep both local offsets.
            checks.append([key,k,i,j,t,u,shift,target,target2,a0,b0,a1,b1,int(x[t:t+16]==y[u:u+16])])
    return 'paired',len(A),len(B),changes,checks
def compare(mode,seq=cases,label='extra'):
    items=rows(w/(label+'.csv'));meta=prior|{q['name']:q for q in items}
    libhashes=[];spans=[];deltas=[]
    pairs=list(seq())
    assert len({key for key,p in pairs})==len(pairs)
    assert set(q['name'] for q in items)=={key for key,p in pairs if key not in prior}
    for key,p in pairs:
        q=meta[key]
        assert sha(p)==q['input']
        paths=[Path(str(p)+'.archive.obj')]+[base(key)/(key+'-'+s+'.obj') for s in ('g17g','g17s')]
        for path,tag in zip(paths,['runtime','g17g','g17s']):
            assert sha(path.with_suffix('.bin'))==q[tag]
        R,G,S=info(paths[0]),g17g(paths[1]),info(paths[2])
        for path,target in zip(paths[1:],[339,355]):
            assert struct.unpack_from('<I',path.with_suffix('.gpu').read_bytes(),8)[0]==target
        x=R['main'];y=S['main']
        assert str(x==y)==q['same_runtime'] and str(G['main']==y)==q['same_arch']
        status,n,m,diffs,changes=align(key,x,y)
        spans.extend(diffs);deltas.extend(changes)
        checks=['main','prefix','__TEXT','relocs','__GPU_METADATA','__GPU_LD_MD','__GPU_ARCH_LD_MD','__GPU_STATS_MD']
        binary=[int(left[t]==S[t]) for left in [G,R] for t in checks]
        libhashes.append([key,len(x),len(y),len(y)-len(x),status,n,m,len(diffs),
                          sum(z[3]-z[2] for z in diffs),sum(z[5]-z[4] for z in diffs),
                          sum(z[6]!=0 for z in changes),len(changes),*binary])
    suffix=' '.join(s+'_'+t.strip('_').lower() for s in ('arch','runtime') for t in checks)
    save(w/(label+'-objects.csv'),'name runtime offline delta kind edges_rt edges_nt spans window_rt window_nt shifted inspect '+suffix,libhashes,mode)
    save(w/(label+'-spans.csv'),'name index begin_rt end_rt begin_nt end_nt block_rt block_nt',spans,mode)
    save(w/(label+'-edges.csv'),'name index pc_rt pc_nt target_rt target_nt displacement landmark_rt landmark_nt to_rt to_nt from_rt from_nt target16',deltas,mode)
    print(label,len(pairs),Counter(q[4] for q in libhashes),'spans',len(spans),'edges',len(deltas))
    print('same',[(t,sum(q[12+j] for q in libhashes)) for j,t in enumerate(suffix.split())])
if __name__=='__main__':compare(sys.argv[1])
