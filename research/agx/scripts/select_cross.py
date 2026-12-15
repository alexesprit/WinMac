"""Cross-target the exact AIRs used for selector interventions."""
from select_high import *
def selection():
    for op,via in matrix:
        for label in ['first','full','xor8','unused']:
            yield ident(op,via,label)
    for op in ('sample','gather'):
        for k in (0,15):yield f'ctx-{op}-half-{k}'
        for name in ('dense16','back16','spread16'):yield f'tex-{op}-{name}'
    for op,label,images,states in jobs_joint():yield 'joint-'+op+'-'+label
    for op,n,d in wide_trials():yield f'wide-{op}-{n}-{d}'
    for n,name,order in high_jobs():yield f'high-{n}-{name}'
def cross(task):
    import elementary_cross as c
    job=c.driver(lab/'targets')
    assert len(set(selection()))==len(list(selection()))
    path=logs/'cross.csv'
    done={z['name'] for z in rows(path)} if path.exists() else set()
    if task=='run':
        with path.open('a',buffering=1) as f:
            job.w=csv.writer(f)
            if not f.tell():job.w.writerow('name input runtime g17g g17s same_arch same_runtime'.split())
            for n in selection():
                if n in done:continue
                ar=(lab/(n+'.archive')).read_bytes()
                _,_,p,size,_=struct.unpack_from('>5I',ar,8)
                assert ar[p:p+4]==b'MTLB' and struct.unpack_from('<Q',ar,p+16)[0]==size
                lib=job.out/(n+'.metallib');lib.write_bytes(ar[p:p+size])
                job.compile_one(n,lib,'test',info(n)['main'])
    data=[]
    for n,r in zip(selection(),rows(path),strict=True):
        assert r['name']==n and sha(job.out/(n+'.metallib'))==r['input']
        m=info(n)
        vals=[m['__TEXT']]
        assert r['runtime']==digest(m['main'])
        for arch,sub in [('g17g',339),('g17s',355)]:
            p=job.out/(n+'-'+arch+'.gpu')
            assert struct.unpack_from('<I',p.read_bytes(),8)[0]==sub
            obj=p.with_suffix('.obj')
            blob=obj.read_bytes()
            cpu,target,kind,sect=pp.sections(blob)
            assert (cpu,target,kind)==(pp.GPU_CPU,sub,1)
            offset,size,_=sect['__TEXT','__text']
            main=p.with_suffix('.bin').read_bytes()
            whole=blob[offset:offset+size]
            assert digest(main)==r[arch] and main and whole.endswith(main)
            vals.append(whole)
        data.append([n,int(vals[0]==vals[2]),int(vals[1]==vals[2]),*[digest(v) for v in vals]])
    save(logs/'cross-text.csv','name same_local same_arch local g17g g17s',data,task)
    print('cross',len(data),Counter((r[1],r[2]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    cross(task)
