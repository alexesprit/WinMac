"""Run the active vector libraries with the private native-abc / PR71 archive driver."""
from matrix_device import *
from matrix_version import version
def source():
    preceding=fixture_host().split('static void run(int,int,int,int,int,int,int,int,int,int);')[0]
    preceding=once(preceding,'static void load(int h, int v) {','''static MTLSize dims(int h){return h==1?MTLSizeMake(256,1,1):MTLSizeMake(4,64,1);}
static void load(int h, int v) {''')
    preceding=once(preceding,'int t = h ? 8 : 16;','int t=16;')
    preceding=once(preceding,'d.requiredThreadsPerThreadgroup=MTLSizeMake(t,t,1);','d.requiredThreadsPerThreadgroup=dims(h);')
    return preceding+(src/'matrix_vector_host.inc').read_text()

def fixtures(label):
    if label=='pilot':
        return [[h,256,32,0,m,39,0,0,1] for h in range(3) for m in (1,2,3,4,5,6,0)]
    if label=='views':
        return [[h,256*(s+1),48,s,m,slot,f,0,1] for h in range(3)
                for s in [0,1]for f,slot in [(0,39),(1,273)]for m in (1,0,4,5,8,10,11)]
    raise ValueError(label)
def run_fixtures(task,tag,inputs,keys,library=None,build=False,driver='vectorHost1',source_fn=source):
    out=data/tag;logs=raw/tag
    if task=='run':
        for p in [out,logs]:p.mkdir(exist_ok=True)
    f,exe=host(task,driver,source_fn())
    assign(task,logs/'plan.txt',''.join(' '.join(map(str,r))+'\n' for r in inputs))
    libs=[]
    for h in sorted(set(q[0]for q in inputs)):
        for name in keys:
            origin=data/'cases1'/f'{vectors[h]}-{name}.metallib'if name in ('current','fp16')else library
            if isinstance(origin,dict):origin=origin[h,name]
            path=out/f'h{h}-{name}.metallib'
            assign(task,path,origin.read_bytes())
            libs.append([path.name,sha(path)])
    cmd=[str(exe),*keys]
    assign(task,logs/'inputs.json',json.dumps(dict(plan=sha(logs/'plan.txt'),libraries=libs,
        host=sha(f),exe=sha(exe),cmd=cmd),indent=2))
    if build:return
    if task=='run'and not (logs/'timing.csv').exists():
        held=view_combo.lock()
        with (logs/'timing.csv').open('x')as a,(logs/'load.log').open('x')as b,(logs/'plan.txt').open()as c:
            sp.run(cmd,cwd=out,stdin=c,stdout=a,stderr=b,timeout=240,check=True)
    assert (logs/'load.log').read_text().startswith('Apple M5 Pro')
    for name,_ in libs:assert (out/(name+'.archive')).stat().st_size>0
    sample=rows(logs/'timing.csv')
    assert len(sample)==len(keys)*sum((t+3 if t else 1)for *_,t,_ in inputs)
    checks=[];times=[];grouped=defaultdict(list)
    for q in sample:grouped[int(q['case']),int(q['id'])].append(q)
    with (out/'records.bin').open('rb')as stream:
        def pull(n):
            words=memoryview(stream.read(2*n)).cast('H')
            assert len(words)==n
            return words
        for j,(h,k,n,s,mode,slot,flag,trials,reps) in enumerate(inputs):
            refs=[pull(n)for _ in range(3)]
            for v,name in enumerate(keys):
                result=pull(n)
                if not v:refs.append(result)
                diff=[sum(a!=b for a,b in zip(result,r,strict=True))for r in refs]
                block=grouped[j,v]
                assert [int(q['t'])for q in block]==list(range(-3 if trials else -1,trials))
                assert all([int(q[k1]) for k1 in ('h','k','n','s','mode','slot','integer')]==inputs[j][:7]
                           and q['name']==name for q in block)
                row=next(q for q in block if int(q['t'])==-1)
                assert diff==[int(row[q])for q in ('tree','wave','full','base')]
                assert all(int(q['count'])==(1 if int(q['t'])<0 else reps)for q in block)
                prefix=[j,h,k,n,s,mode,slot,flag,name]
                rawdiff=max([int(q['base'])for q in block if int(q['t'])>=-1])
                checks.append([*prefix,*diff,rawdiff,row['word'],hashlib.sha256(result).hexdigest()])
                if trials:
                    us=[float(q['us']) for q in block if int(q['t'])>=0]
                    times.append([*prefix,trials,reps,median(us),min(us),max(us),rawdiff])
        assert not stream.read(1)
    head='case h k n segment mode slot integer path '
    save(logs/'diff.csv',head+'tree wave full base max_bad word digest',checks,task)
    save(logs/'summary.csv',head+'trials reps us min max max_bad',times,task)
    save(logs/'hashes.csv','path digest',[[q.name,sha(q)]for q in sorted(out.iterdir())if q.is_file()],task)
    for h in range(3):
        for key in keys:
            group=[r for r in checks if r[1]==h and r[8]==key]
            if not group:continue
            print(h,key,'words',sum(q[3]for q in group),'tree wave full current max',*[sum(q[i]for q in group)for i in range(9,14)])
    return checks,times
if __name__=='__main__':
    task,tag,label,*opt=sys.argv[1:];locations(task)
    run_fixtures(task,tag,fixtures(label),['current','fp16'],build=bool(opt))
