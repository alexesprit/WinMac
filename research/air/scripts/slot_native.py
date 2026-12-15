"""Create the replay's exact shape PSOs and compare matched extracted compute objects."""
from slot_lighting import *
native=FunctionType(lp.ac.archive.__code__,dict(vars(lp.ac),logs=log))
def examine(task,group):
    output=[]
    refs={}
    for row in rows(log/(group+'.csv')):
        key=row['program'];mode=row['mode']
        p=library(key+'-'+mode)
        assert sha(p)==row['lib']
        dims=['4' if key.startswith('nohair') else '8','8','1']
        nr=native(task,p,dims)
        z=lp.ac.u.info(lp.ac.u.native_path(p).with_suffix('.obj'))
        if key not in refs:refs[key]=z
        ref=refs[key]
        same=[int(z[what]==ref[what]) for what in ['main','prefix','__GPU_METADATA','__GPU_LD_MD','relocs']]
        syms=Counter(sym.decode() for _,_,sym in z['relocs'])
        output.append([key,mode,*dims,sha(p),*nr,*same,json.dumps(syms,sort_keys=True)])
        print(key,mode,nr[1:3],nr[4:7],nr[9],same,flush=True)
    write(log/(group+'-native.csv'),'program mode x y z lib archive simd tg main bytes f0 f14 pre hashpre relocs obj same_main same_prefix same_md same_loader same_reloc symbols',output,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for group in steps:examine(task,group)
