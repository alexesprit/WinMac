"""Platform selection, descriptor and diagnostic controls. No dispatch."""
from nt_flags import *
folder=d/'platform';raw=w/'platform'
for x in (folder,raw):x.mkdir(exist_ok=True)
def configs():
    # Control both installed macOS families as advertised by metal-nt -i.
    for key,minimum,sdk,fields,flags in [
            ('current','26.6.2','27.3',{},[]),
            ('next','27.0','27.3',{},[]),
            ('next-point','27.3','27.3',{},[]),
            ('unbound','26.6','27.0',{'max_total_threads_per_threadgroup':None},[]),
            ('mode64','26.6','27.0',{'max_total_threads_per_threadgroup':64},[]),
            ('last','26.6','27.0',{},['-mllvm','-print-after=mtl-fetch-all-unaligned'])]:
        yield key,minimum,sdk,fields,flags
def go(h,variant,minimum,sdk,fields,flags,mode,source=None):
    name=h+'-'+variant
    src=source or file(h,'.metallib')
    script=folder/(name+'.mtlp-json')
    log=raw/(name+'.log')
    out=folder/(name+'.gpu')
    desc={'compute_function':'main','max_total_threads_per_threadgroup':32,**fields}
    config={'pipelines':{'compute_pipelines':[{k:v for k,v in desc.items() if v is not None}]}}
    if mode=='run' and not log.with_suffix('.json').exists():
        script.write_text(json.dumps(config))
        if not compiler(src,script,out,flags,log,minimum=minimum,sdk=sdk):extract(out)
    meta=json.loads(log.with_suffix('.json').read_text())
    assert meta['input']==sha(src) and meta['script']==sha(script) and json.loads(script.read_text())==config
    assert meta['cmd'][3:7]==[minimum,sdk,'-arch','applegpu_g17s']
    assert meta['cmd'][9:-5]==flags
    if meta['status']:return [h,variant,minimum,sdk,meta['status'],len(log.read_bytes()),'-','-','-','-']
    z=out.with_suffix('.bin')
    assert struct.unpack_from('<I',out.read_bytes(),8)[0]==355
    old=base(h)/(h+'-g17s.bin')
    rt=Path(str(src)+'.archive.bin')
    return [h,variant,minimum,sdk,0,log.stat().st_size,z.stat().st_size,int(sha(old)==sha(z)),int(sha(rt)==sha(z)),sha(z)]
def run(mode):
    output=[]
    for q in [focus,'ccb2','4653','0926','776d']:
        h,=[v['hash'] for v in series if v['hash'].startswith(q)]
        for cfg in configs():
            row=go(h,*cfg,mode)
            print(h[:4],*row[1:-1],flush=True)
            output.append(row)
    save(w/'platform.csv','hash mode min sdk status log_bytes bytes old runtime sha',output,mode)
if __name__=='__main__':run(sys.argv[1])
