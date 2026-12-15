"""Use ordinary serializer scripts as templates for diagnostics and reduced key sets."""
from fc_metal4 import *
def file4(p,short=False):
    return out4/p.stem/('few0.archive' if short else 'pack0.archive')
def build_pack(task,h,stage,trace,short):
    p=filename(h,stage,trace)
    d=directory(task,p)
    target=file4(p,short)
    source=filename(h,stage,0)
    requested=keys4[:3] if short else keys4
    stub=out4/source.stem/f'case{requested[-1]}.archive.script'
    check_script(source,stub,[8,4,1],requested)
    if trace:
        text=once(stub.read_text(),str(source),str(p))
        stub=d/target.with_suffix('.script').name
        assign(task,stub,text)
        check_script(p,stub,[8,4,1],requested)
    name=p.stem+('-few' if short else '-offline')
    offline(task if trace or short else 'audit',name,p,stub,target)
    blob=target.read_bytes()
    texts={b:pg.sections(case(p,b))['__TEXT'] for b in keys4}
    for b in keys4:
        assert blob.count(texts[b])==sum(texts[b]==texts[k]for k in requested),(p,b,short)
    return [h,stage,trace,short,sha(p),sha(stub),sha(target),len(blob),*[blob.count(texts[k])for k in keys4]]
def packs(task,h):
    data=[]
    for st in mx.compilers:
        for trace in range(2):
            for short in range(2):data.append(build_pack(task,h,st,trace,short))
    save(log4/(h+'-files.csv'),'hash stage trace partial lib script archive bytes fallback k0 k1 k2 k3',data,task)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    for h in mx.subset(ids):packs(task,h)
