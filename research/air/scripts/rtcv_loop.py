"""Measure widening elimination on the same isolated 21-block Resolve loop and host tables."""
from rtcv import *
from slice_short import slice_dir,run,counts,mixed,audit
from slice_check import names,data
modes=['union','cv-copy','cv-same','cv-early','cv-full']
def generate():
    b=(slice_dir/'union.metallib').read_bytes()
    text=(slice_dir/'union.ll').read_text()
    same,n,folds,_=merge(text)
    assert n==46 and folds==18
    with (r/'loop.csv').open('w') as f:
        w=csv.writer(f);w.writerow('mode calls fma loads writes library ir'.split())
        for mode,edit,opt in [('union',None,None),('cv-copy',text,'verify'),('cv-same',same,'verify'),
                ('cv-early',None,'function(early-cse)'),('cv-full',None,'function(early-cse,instcombine,simplifycfg,gvn,dce)')]:
            stem=slice_dir/mode
            if opt:
                lib,code=optimize(b,opt,edit)
                stem.with_suffix('.metallib').write_bytes(lib)
                stem.with_suffix('.ll').write_text(code)
            else:code=text
            rec=[mode,count(code),*other(code),sha(stem.with_suffix('.metallib')),sha(stem.with_suffix('.ll'))]
            print(rec[:5]);w.writerow(rec)
def bench():
    for name,table in [('mix',mixed),('short',counts(4))]:
        for rev in (False,True):
            label='cv-'+name+('-rev' if rev else '-fwd')
            print(label,flush=True)
            if not (root/'rt/raw'/label).exists():run(label,rev,8192,12,table,modes=modes)
def check():
    for name in ('mix','short'):
        d=root/'rt/raw'
        lab=['cv-'+name+'-'+t for t in ('fwd','rev')]
        audit(lab,'cv-'+name+'.csv')
        old=d/(name+'-fwd')
        for tag in lab:
            f=d/tag
            assert sha(old/'table.bin')==sha(f/'table.bin')
            for i in range(12):
                assert sha(old/f'input-{i}.bin')==sha(f/f'input-{i}.bin')
                assert data(old/f'output-{i}-{names(old).index("union")}.bin')==data(f/f'output-{i}-{names(f).index("union")}.bin')
        for k in modes:
            body=d/lab[0]/(k+'.metallib.archive.bin')
            print(k,body.stat().st_size,sha(body)[:16])
if __name__=='__main__':
    for n in sys.argv[1:]:{'build':generate,'bench':bench,'audit':check}[n]()
