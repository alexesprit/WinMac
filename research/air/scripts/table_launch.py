"""Check synthesized libraries on two data patterns, including all guard bytes."""
from table_ir import *
host=out/'table-probe'
load=FunctionType(execute.__code__,dict(vars(mem_case),exe=host))
def setup(task):
    s=FunctionType(ba.host_src.__code__,dict(vars(ba),multi=bh.table_host))()
    p=host.with_suffix('.m')
    if task=='run' and not host.exists():
        p.write_text(s)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',p,'-o',host],check=True)
    assert p.read_text()==s
    save(notes/'host.csv','base source binary',[[sha(bh.table_host.with_suffix('.m')),sha(p),sha(host)]],task)
def play(task,ex):
    arc=ex.path('archive');digests=[]
    for j in (0,1):
        res=ex.path(f'{j}.out')
        if task=='run' and not res.exists():load(ex,arc,'write' if not j else 'load',j,res)
        digests.append(exact(res,ex,j))
    if task=='run' and not ex.path('bin').exists():extract(arc)
    a=sections(ex)
    assert arc.read_bytes().count(a['obj'])==1
    return [sha(arc),sha(a['obj']),*digests]
def run(task):
    data=[]
    for n,m in cases():
        e=inputs_for(n,m)
        refs=[sections(z) for z in (e,cached(n,m),ordinary('constant',n,m))]
        for k in variants:
            rec=result(e,k);inputs=play(task,rec)
            for j,h in enumerate(inputs[-2:]):assert h==sha(e.path(f'{j}.out'))
            q=sections(rec)
            scores=[int(q[f]==d[f]) for d in refs for f in ['main','prefix','__GPU_METADATA','relocs']]
            if k in ['repack','held']:
                pos=int(k=='held')*4
                assert all(scores[pos:pos+4]),(n,m,k,scores)
            data.append([rec.name,n,m,k,sha(rec.path('metallib')),*inputs,*scores,len(q['main']),len(q['prefix']),
                         *meta.decode(q['__GPU_METADATA'])[:4],sha(q['main']),sha(q['prefix'])])
        print(n,m,[r[9:21:4] for r in data[-len(variants):]],flush=True)
    save(notes/'results.csv','name n scope variant lib archive obj one two d_main d_prefix d_md d_r held_main held_prefix held_md held_r c_main c_prefix c_md c_r bytes pre f0 f1 f3 f14 main prefix',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    setup(task);run(task)
