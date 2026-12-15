"""Perturb the scalar and binding proofs in memory. Never dispatch excluded inputs."""
from word_ir import *
from copy import deepcopy

def run(task):
    checks=rows(raw/'checks.csv')
    assert len(checks)==45 and all(all(r[k]=='0' for k in 'xyzw')for r in checks)
    native=rows(raw/'native.csv')
    assert len({(r['data'],r['main'])for r in native})==1
    h=lp.targets[0];bad=[]
    def reject(label,fn,*args):
        try:fn(*args)
        except Unknown as e:bad.append([label,str(e)])
        else:raise ValueError(label)
    views=rows(stems(h)[1]/'views.csv')
    for key,value in [('words','0'),('words','17'),('words',str(1<<30)),('tag','0'),('tag',str((1<<31)+1)),('tag',str(3<<30))]:
        mock=deepcopy(views);mock[0][key]=value
        fn=FunctionType(strict_inputs.__code__,dict(globals(),rows=lambda p:mock))
        reject('view '+key+'='+value,fn,h)
    for stage in compilers:
        text=source(h,stage)[1].read_text()
        p=Proof(text)
        table=uses(p.body)
        value=next(row[2]for row in facts(h,text)if row[-1]=='x')
        key=scalar(table,value)
        vec=table[value][0].split(' = ')[0].strip()
        assert table[vec][0].strip().startswith(key+' = ')
        for name,tgt in [('status',value),('lane',vec),('double',value),('second',vec),('swizzle',vec)]:
            use={k:v[:] for k,v in table.items()}
            if name=='status':use[tgt][0]=use[tgt][0][:-1]+'1'
            if name=='lane':use[tgt][0]=use[tgt][0][:-1]+'2'
            if name=='swizzle':use[tgt][0]=use[tgt][0].replace('extractelement','shufflevector')
            if name in ('double','second'):use[tgt].append(use[tgt][0])
            reject(stage+'-'+name,scalar,use,value)
    write(raw/'negative.csv','input reason',bad,task)
    print('negative tests',len(bad))
    data=[]
    for k in ['four-6','four-8','reuse','reuse8']:
        parent=rt/'nested'
        src=parent/(k+'.mm')
        text=src.read_text()
        assert 'MTLPixelFormatR32Uint' in text
        assert 'cb.gpuAddress,view.gpuResourceID._impl,cb.length' in text
        assert 'newTextureWithDescriptor:td offset:0 bytesPerRow:cb.length' in text
        assert '[keep addObject:cb]' in text
        data.append([k,sha(src),sha(parent/k)])
    write(raw/'host.csv','name src exe',data,task)
    print('contracts',len(data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run(task)
