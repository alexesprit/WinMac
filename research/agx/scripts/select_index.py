"""Can varying the texture index reproduce the lighting encoding?"""
from select_correct import *
def driver(op,via):
    if via in (0,1):return machine(op,bool(via))
    assert via==2
    return lab/('index-depth' if op=='compare' else 'index-color')
def setup_index(task):
    jobs=[]
    for op in ('sample','compare'):
        text=machine(op,True).with_suffix('.m').read_text()
        text=text.replace('newBufferWithLength:3*24','newBufferWithLength:4*24')
        text=text.replace('((uint64_t *)heap.contents)[7]=image.gpuResourceID._impl;',
                          'for(int k=0;k<4;k++)((uint64_t *)heap.contents)[3*k+1]=image.gpuResourceID._impl;')
        assert '[3*k+1]=' in text and '4*24' in text
        exe=driver(op,2);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(text)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert src.read_text()==text
        jobs.append([op,sha(src),sha(exe)])
    save(logs/'index-host.csv','kind source exe',jobs,task)
def msl(op,via,order,keep):
    s=gen(op,bool(via),order,keep)
    if via==2:
        assert s.count('heap[2].im')==len(order)
        return s.replace('heap[2].im','heap[i&3u].im')
    return s
def ident(op,via,name):
    return 'index-'+op+'-'+name if via==2 else key_for(op,bool(via),name)
def info(key):
    z=pp.info(lab/(key+'.obj'));assert not z['relocs']
    return z
def one(task,op,via,name,order,keep):
    k=ident(op,via,name)
    r=run_case(task,k,msl(op,via,order,keep),model(op,order),driver(op,via))
    z=info(k)
    hits=list(candidates(z['main']))
    print(k,len(order),len(z['main']),[x[1] for x in hits[:2]],[x[2] for x in hits],flush=True)
    return [op,via,name,json.dumps(order),json.dumps(keep),*r,json.dumps(hits)]
def batch2(task,group,jobs):
    data=[]
    for job in jobs:data.append(one(task,*job))
    save(logs/(group+'.csv'),'op via label order keep '+heading+' candidates',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    setup_index(task)
    batch2(task,'indexed',((op,2,name,o,k) for op,name,o,k in pilot()))
