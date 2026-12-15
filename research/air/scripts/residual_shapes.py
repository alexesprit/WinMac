"""Use the retained native-abc adapter for the recorded shapes outside the PR58 ABI."""
from residual_run import *
import shape_bench as sb,shape_check as check
from collections import defaultdict
record=data/'shapes';repout=out/'shapes';inputs=runner.a/'shapes'
arms=dict(tag='tagged',src='srcsrv',graph='ssaBR',view='viewthrp')
masks=['orig','copy','bare']
labels=['current',*[tag+'_'+v for tag in arms for v in masks],'msl']
baseline=['current','msl']
def library(folder,h,label):return folder/f'h{h}-{label}.metallib'
def generate(task,d=record,log=repout):
    if task=='run':
        for p in d,log:p.mkdir(exist_ok=True)
    provenance=[];changes=[]
    for h in range(3):
        for l in baseline:assign(task,library(d,h,l),library(inputs,h,l).read_bytes())
        for group,name in arms.items():
            p=library(inputs,h,name)
            direct=group in ('graph','view')
            before=p.read_bytes()
            bc=unwrap(before)
            src=sp.check_output([root/'air/scripts/py',root/'air/scripts/residual_dump.py',p],text=True)if direct else lp.typed(bc)
            modified,proof=rewriter(src,group=='graph')
            changes.extend([[h,group,*v] for v in proof])
            for mode in masks:
                q=library(d,h,group+'_'+mode)
                lib=before
                if mode!='orig':
                    lines=src if mode=='copy' else modified
                    f=q.with_suffix('.ll')
                    assign(task,f,lines)
                    if direct:
                        r=sp.run([root/'air/scripts/py',root/'air/scripts/fc_direct.py',f],capture_output=True,check=True)
                        if mode=='copy':assert r.stderr.decode()==src
                        content=lp.word(r.stdout)
                    else:content=assemble(lines)
                    lib=pack(before,content)
                assign(task,q,lib)
                provenance.append([h,group,name,mode,sha(p),sha(q),int(unwrap(lib)==bc)])
    assert len(changes)==192
    save(log/'modules.csv','h group source mode input output same_bc',provenance,task)
    save(log/'chains.csv','h group select a b sum test corrected native',changes,task)
    print('matched',len(changes),'unchanged reprints',sum(x[-1] for x in provenance if x[3]=='copy'))
def shapes():
    # Read the already cross-checked dimensions. No input generation outside the adapter.
    counts={tuple(map(int,list(r.values())[:-1])):int(r['count'])for r in rows(root/'replay/raw/shapes/counts.csv')}
    assert len(counts)==68 and sum(counts.values())==2592
    frames=rows(inputs/'frequency.csv')
    assert sha(inputs/'frequency.csv')=='dcaa642cf0cbe732ee007da71113f088ab184f29f4181ccdbc5e17d4f7b5069d'
    assert len(frames)==902
    true=Counter()
    for row in frames:
        f,h,m,k,n,s,num=map(int,row.values())
        true[h,m,k,n,s]+=num
    assert counts==true
    return counts
def regions(task,dest,pool):
    table=[]
    for h in range(3):
        for key in arms:
            for mode in masks:
                orig=pg.sections(library(pool,h,key+'_orig'))
                current=pg.sections(library(pool,h,key+'_'+mode))
                flags=[int(current[v]==orig[v])for v in ['main','prefix','__GPU_METADATA','relocs']]
                table.append([h,key,mode,len(current['main']),len(current['prefix']),*flags,hashlib.sha256(current['main']).hexdigest()])
    save(dest/'native.csv','h group mode main prefix same_main same_prefix same_md same_rel digest',table,task)
    print('changes',[(r[0],r[1],r[5:9])for r in table if r[2]=='copy'and not all(r[5:9])])
def checked(task,phase,base,pool):
    # Run the saved checker in fresh staging, including in audit mode.
    a=base/phase
    check.work=pool
    with tempfile.TemporaryDirectory()as tmp:
        check.raw=Path(tmp)
        (check.raw/'counts.csv').symlink_to(root/'replay/raw/shapes/counts.csv')
        here=check.raw/phase;here.mkdir()
        for f in ['manifest.json','archive-hashes.json','plan.txt','measure.csv','outputs.bin']:
            (here/f).symlink_to(a/f)
        check.audit(phase)
        for f in ['checked.json','medians.csv','weighted.csv']:
            assign(task,a/f,(here/f).read_bytes())
    audit=[(p.name,sha(p))for p in sorted(a.iterdir())if p.is_file()and p.name!='checksums.csv']
    save(a/'checksums.csv','local_file sha256',audit,task)
def exercise(task,phase,keys=labels,source=record,base=repout):
    assert phase in ('diag','forward','back','split','one','oneback')
    pool=source/phase
    dest=base/phase
    if task=='run':pool.mkdir(exist_ok=True)
    for h in range(3):
        for name in keys:
            assign(task,library(pool,h,name),library(source,h,name).read_bytes())
    for f in ['bench-study','bench-study.m']:
        if task=='run'and not(pool/f).exists():shutil.copy2(inputs/f,pool/f)
        assert sha(pool/f)==sha(inputs/f)
    reverse=phase in ('back','split','oneback');split=phase=='split'
    trials=len(keys)
    reps=1 if phase.startswith('one')else 32
    dims=sb.diag()if phase=='diag'else sorted(shapes(),reverse=reverse)
    aux=dict(modes=(0,1,5),chains=(1,3))if phase=='diag'else {}
    if task=='run'and not(dest/'archive-hashes.json').exists():
        assert not dest.exists()
        sb.work=pool;sb.raw=base
        sb.run(phase,keys,dims,trials,reps,reverse=reverse,split=split,**aux)
    info=json.loads((dest/'manifest.json').read_text())
    assert info['variants']==keys and info['reps']==reps and info['trials']==trials and info['reverse']==reverse
    assert info['executable']==sha(pool/'bench-study') and info['source']==sha(pool/'bench-study.m')
    assert info['split']==split and (dest/'load.log').read_text().startswith('Apple M5 Pro')
    if keys==labels:regions(task,dest,pool)
    checked(task,phase,base,pool)
    assert [tuple(map(int,list(r.values())[:5]))for r in rows(dest/'medians.csv')]==sorted(dims)
if __name__=='__main__':
    task,phase=sys.argv[1:];assert task in ('run','audit')
    generate(task if phase=='build' else 'audit')
    if phase!='build':
        if task=='run':held=view_combo.lock()
        exercise(task,phase)
