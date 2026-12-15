"""Historical inputs, shape bounds and live WinMac pre-serialization graph fixtures."""
from matrix_inputs import *
def baseline(task):
    freq,frames=workload(task)
    prior=rows(old/'check.csv')
    controls=[]
    for v in prior:
        if v['kernel']not in ('simd8','tensor32'):continue
        if int(v['batch'])!=1:continue
        assert v['trial']=='-1' and int(v['vs_capture'])>=0
        h,m,k,n,z=map(int,[v[j]for j in ('shader','m','k','n','slice')])
        if (h,m,k,n,z)not in freq:continue
        controls.append([h,m,k,n,v['kernel'],int(v['mode']),int(v['reps']),m*n,int(v['vs_capture']),int(v['guard'])])
    save(raw/'prior.csv','h m k n label mode reps words diff guard',controls,task)
    print('prior',len(controls),[(x[4],x[-2])for x in controls if x[1:4]==[200,128,128]and x[5]==0])
    assert {x[4]:x[-2]for x in controls if x[1:4]==[200,128,128]and x[5]==0}=={'simd8':20913,'tensor32':19375}
    actual=Counter()
    for r in rows(abc/'live-checks.csv'):
        h,m,k,n,z,num=map(int,r.values());actual[h,m,k,n,z]+=num
    print('additional live checks',len(actual),sum(actual.values()),'new dimensions',len(set(actual)-set(freq)))
    geometry=[]
    for q,c in sorted(freq.items()):
        h,m,k,n,z=q
        ideal=2*(m*k+k*n+2*m*n)
        def tile(s):return math.ceil(m/s)*math.ceil(n/s)*s*s*k
        geometry.append([*q,c,actual[q],m*k*n,ideal,2*m*k*n/ideal,tile(8),tile(32),int(m%8==n%8==0),
                         int(m%32==n%32==0),int(m<=64 if h==0 else m<=32)])
    save(raw/'shape-bounds.csv','h m k n slice count live mac useful_bytes flop_byte mma8 tile32 aligned8 aligned32 dock_grid',geometry,task)
    print('shapes calls weighted_MACs ideal_bytes useful_fraction_8 useful_fraction_32 aligned8 aligned32 dock_grid')
    for h in [0,1,2,None]:
        g=[v for v in geometry if h is None or v[0]==h]
        num=lambda j:sum(v[j]*v[5]for v in g)
        print(h,len(g),sum(v[5]for v in g),num(7),num(8),fraction(num(7),num(10)),fraction(num(7),num(11)),num(12),num(13),num(14))
    print('calls by sample',sorted(Counter(sum(r.values())for r in frames.values()).items()))
def compile_graphs(task):
    tree=data/'ssa';dest=raw/'ssa'
    if task=='run':
        for p in tree,dest:p.mkdir(exist_ok=True)
    compile=root/'direct/artifacts/module/compiler/target/release/examples/vote_emit'
    manifest=[];rejected=[]
    for row in rows(raw/'coverage.csv'):
        h=row['hash'];category=row['category']
        if category=='other'and not(int(row['smaller'])or 'DotOperation' in row['program']):continue
        f=tree/(h+'.ssa');source=reports/'containers'/(h+'.cdxil')
        assert sha(source)==row['digest']
        log=dest/(h+'.log')
        if task=='run'and not f.exists() and not log.exists():
            env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
            with log.open('x')as out:
                sp.run([compile,source],stdout=out,stderr=out,check=False,
                    env=dict(env,STUDY_SSA=str(f),STUDY_DEMAND='1',STUDY_VOTES='2',STUDY_READERS='off',
                             STUDY_SCOPE='off',STUDY_LDS='off'),timeout=60)
        if not f.exists():
            reason=re.search(r'unsupported (?:effect|type) (.+)',log.read_text())
            assert reason,(h,log)
            rejected.append([h,category,reason[1],sha(log),sha(compile)])
            print('refused',h,category,reason[1][:55])
            continue
        s=f.read_text()
        ref=study/f'h{programs.index(h)}-fp16.ssa'if h in programs else None
        info=[h,category,*s.splitlines()[0].split()[1:],s.count('half cast FpTrunc '),s.count('float bin Mul '),
              s.count('float call dx.op.tertiary.f32 '),s.count('float bin Add '),int(sha(f)==sha(ref))if ref else '',sha(f),sha(log),sha(compile)]
        manifest.append(info)
        print(*info[:11])
    save(dest/'refused.csv','hash category reason trace compiler',rejected,task)
    save(dest/'programs.csv','hash category x y z lds_words wave trunc mul mad add equals_fp16 graph trace compiler',manifest,task)
if __name__=='__main__':
    task,phase=sys.argv[1:]
    locations(task)
    {'context':baseline,'graphs':compile_graphs}[phase](task)
