"""Compare all cases with their original archived programs and matched cleanup controls."""
from view_build import *
def native(task,h,modes):
    a,r=stems(h)
    fn=FunctionType(lp.ac.archive.__code__,dict(vars(lp.ac),logs=r))
    data=[]
    for stage in compilers:
        base=ed.info(file(h,stage,'orig'))
        for mode in modes:
            p=file(h,stage,mode)
            record=fn(task,p,['32','1','1'])
            z=ed.info(p)
            prior=ed.info(file(h,stage,'clean'))
            same=[int(base[part]==z[part]) for part in ('main','prefix','__GPU_METADATA','relocs')]
            print(h[:4],stage,mode,record[4:7],same,'delta',len(z['main'])-len(prior['main']),flush=True)
            data.append([stage,mode,sha(p),*record,*same,len(base['main']),len(z['main'])-len(prior['main']),
                         int(z['main']==prior['main'])])
    write(r/('native-'+'-'.join(modes)+'.csv'),
        'stage mode lib archive simd tg main bytes f0 f14 pre prefix relocs obj same_main same_pre same_md same_reloc original delta same_clean',data,task)
if __name__=='__main__':
    task,subset,*modes=sys.argv[1:];assert task in ('run','audit') and modes
    for h in target_set(subset):native(task,h,modes)
