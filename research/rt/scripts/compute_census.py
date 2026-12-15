"""Extend live graph coverage beyond program-name heuristics.
Inputs are retained local compute containers. Reuse all matching current graphs.
"""
from class_atomic import *
from concurrent.futures import ThreadPoolExecutor
dest=cg/'registered';logs=cr/'registered'
def scan():
    found=inventory();counts={}
    for h,stage,flag,op,n in csv.reader((graph.data.parent/'census.csv').open()):
        if h in found:
            assert stage=='Cs'
            counts.setdefault(h,Counter())[op]+=int(n)
    assert set(found)==set(counts)
    return found,counts
def bucket(h):
    if h in rows:return 'timed'
    if (cr/(h+'.json')).exists():return 'classified'
    return 'rest'
def path(h):
    return {'timed':direct,'classified':cg,'rest':dest}[bucket(h)]/(h+'.ssa')
def program(h):
    p=Program.__new__(Program)
    ctor=Program.__init__
    fn=FunctionType(ctor.__code__,dict(ctor.__globals__,direct=path(h).parent))
    fn(p,h)
    return p
def register(item):
    h,name,c,mode,xsha=item
    p=path(h);src=graph.data/(h+'.cdxil')
    old=bucket(h)
    cmd=[str(exe),str(src),rows[h]['mode'] if h in rows else '0']
    header=[h,name,old,cmd[-1],sha(src),sum(n for k,n in c.items() if k.startswith('buffer_store')),c['buffer_atomic_add']]
    if old=='rest':
        f=logs/(h+'.json')
        env=dict(STUDY_SSA=str(p),STUDY_DEMAND='0',STUDY_VOTES='0',STUDY_READERS='off',STUDY_SCOPE='off',STUDY_LDS='off')
        if mode=='run' and not f.exists():
            if p.exists():
                assert p.read_text().startswith('compute ') and p.with_suffix('.root').exists()
                note='recovered completed files';status=0
            else:
                try:
                    z=sp.run(cmd,capture_output=True,env=dict(os.environ,**env),timeout=45,text=True)
                    status=z.returncode;note=z.stdout+z.stderr
                except sp.TimeoutExpired:status=-1;note='timeout'
            f.write_text(json.dumps(dict(code=status,note=note,cmd=cmd,env=env,src=header[4],exe=xsha),indent=2))
        obj=json.loads(f.read_text())
        assert obj['src']==header[4] and obj['cmd']==cmd and obj['env']==env and obj['exe']==xsha
        if obj['code']:return header+[obj['code']]+['']*11
    b=p.read_bytes();line=b.split(b'\n',1)[0].decode().split()
    assert line[0]=='compute'
    return header+[0,'x'.join(line[1:4]),line[4],b.count(b'\nblock '),b.count(b' call dx.op.bufferStore.'),
        b.count(b' call dx.op.rawBufferStore.'),b.count(b' call dx.op.textureStore.'),b.count(b' call dx.op.atomic'),
        b.count(b' atomic '),b.count(b' cmpxchg '),hashlib.sha256(b).hexdigest(),sha(p.with_suffix('.root'))]
def full(mode):
    dest.mkdir(exist_ok=True);logs.mkdir(exist_ok=True)
    names,counts=scan();vals=[];xsha=sha(exe)
    with ThreadPoolExecutor(3) as workers:
        for x in workers.map(register,[(h,n,counts[h],mode,xsha) for h,n in sorted(names.items())]):
            vals.append(x)
            if len(vals)%500==0:print(len(vals),Counter(x[7] for x in vals),flush=True)
    store_table(cr/'registered.csv','hash name reuse mode source rdna_stores rdna_add status shape lds blocks typed raw images global local cas graph root',vals,mode)
    print('all',len(vals),Counter(q[2] for q in vals),Counter(q[7] for q in vals))
    print('with stores',sum(bool(q[5]) for q in vals),'rejected',sum(bool(q[7]) and bool(q[5]) for q in vals))
if __name__=='__main__':full(sys.argv[1])
