"""Strict PSO comparison. Never dispatch the undocumented binding layouts."""
from corpus_roots import *
ac=lp.ac
capture=FunctionType(ac.archive.__code__,dict(vars(ac),logs=reports))
def native(task,label):
    dims={v['hash']:[v[k] for k in 'xyz'] for v in rows(reports/'selected.csv')}
    src={(v['hash'],v['tag']):v for v in rows(reports/(label+'.csv'))}
    data=[]
    for h in choose(label):
        saved={}
        for k in tags(label):
            p=file(h,k);r=src[h,k];assert r['lib']==sha(p)
            numbers=capture(task,p,dims[h])
            info=ac.u.info(ac.u.native_path(p).with_suffix('.obj'))
            other={'repack':'baseline','stable':'repack' if 'repack' in saved else 'baseline',
                   'early':'baseline','combined':'early','gvn':'baseline','proved':'gvn'}.get(k,k)
            saved[k]=info
            same=[int(saved[other][slot]==info[slot]) for slot in ['main','prefix','__GPU_METADATA','relocs']]
            data.append([h,k,other,r['lib'],*numbers,*same,int(r['loads'])-int(src[h,other]['loads'])])
        print(h,[(x[1],x[8],*x[-5:]) for x in data[-len(saved):]],flush=True)
    write(reports/(label+'-native.csv'),'hash tag reference library archive simd tg main bytes f0 f14 pre hashpre relocs object same_main same_pre same_md same_reloc delta_loads',data,task)
    print('comparisons',Counter((x[1],*x[-5:-1]) for x in data))
if __name__=='__main__':
    guard=lock()
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for label in steps:native(task,label)
