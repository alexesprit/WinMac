"""Strict archive checks for the four MSC arms. Reuse retained matching outputs."""
from loop_panel import *
archive=FunctionType(ac.archive.__code__,dict(vars(ac),logs=raw))
def reuse(task,h,arm,mode,p):
    if (h,arm)!=('230256e20bfd61ab','stock'):return False
    earlier=ac.path('sibling-msc','apple-'+mode)
    assert sha(p)==sha(earlier)
    for suffix in ['.archive','.archive.obj','.archive.bin','.limits']:
        if suffix=='.limits':
            src=ac.logs/(earlier.parent.name+'-'+earlier.stem+suffix)
            dst=raw/(p.parent.name+'-'+p.stem+suffix)
        else:src,dst=Path(str(earlier)+suffix),Path(str(p)+suffix)
        if task=='run' and not dst.exists():shutil.copyfile(src,dst)
        assert sha(src)==sha(dst)
    return True
def capture(task,group):
    data=[]
    for i,h in enumerate(group):
        panel=[]
        assert lib(h,'prefix','lsr').with_suffix('.ll').exists()
        for arm in routes:
            p=source(h,arm)
            orig=ac.u.identify(p)
            pre=hashlib.sha256(ac.u.info(ac.u.native_path(p).with_suffix('.obj'))['prefix']).hexdigest()
            for mode in chains:
                q=lib(h,arm,mode)
                seen=reuse(task,h,arm,mode,q)
                record=archive(task,q,['32','1','1'])
                assert record[1:3]==[32,0]
                if mode=='closed':first=record
                panel.append([h,arm,mode,int(seen),sha(q),*record,*orig,int(record[3]==orig[0]),int(record[8]==pre),
                              int(record[3]==first[3]),record[4]-first[4],record[5]-first[5],record[6]-first[6]])
        spec=('hash arm mode reused lib archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj '
              'original_main original_bytes original_f0 original_f14 same_main same_prefix same_closed delta_bytes delta_f0 delta_f14')
        save(raw/(h+'-native.csv'),spec,panel,task)
        data+=panel
        print(h[:4],[(v[1],v[2],*v[-6:]) for v in panel],flush=True)
    if group==targets:
        builds=rows(raw/'build.csv')
        assert [v['library'] for v in builds if v['mode']!='orig']==[q[4] for q in data]
        save(raw/'native.csv',spec,data,task)
if __name__=='__main__':
    task,*args=sys.argv[1:]
    capture(task,targets[:int(args[0])] if args else targets)
