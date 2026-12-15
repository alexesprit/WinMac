"""Vary pipeline constraints and language version independently, matching replay geometry."""
from select_high import *
def driver_matrix(task,op,kind):
    base=driver(op,1)
    tag=base.name+'-'+kind
    exe=lab/tag
    src=exe.with_suffix('.m')
    x=base.with_suffix('.m').read_text()
    if 'metal32' in kind:x=x.replace('options.mathMode=', 'options.languageVersion=MTLLanguageVersion3_2;\n        options.mathMode=')
    desc=[]
    if 'fixed' in kind:
        desc+=['requiredThreadsPerThreadgroup=MTLSizeMake(64,1,1)','maxTotalThreadsPerThreadgroup=64']
    if 'simd' in kind:desc+=['threadGroupSizeIsMultipleOfThreadExecutionWidth=YES']
    if 'icb' in kind:desc+=['supportIndirectCommandBuffers=YES']
    if desc:
        anchor='        BOOL load ='
        x=x.replace(anchor,''.join('        pipeline.'+d+';\n' for d in desc)+anchor)
    if 'square' in kind:
        x=x.replace('requiredThreadsPerThreadgroup=MTLSizeMake(64,1,1)','requiredThreadsPerThreadgroup=MTLSizeMake(8,8,1)')
        x=x.replace('threadsPerThreadgroup:MTLSizeMake(64,1,1)','threadsPerThreadgroup:MTLSizeMake(8,8,1)')
        if op=='compare':assert 'sourceSize:MTLSizeMake(64,1,1)' in x
    if task=='run' and not exe.exists():
        src.write_text(x)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
    assert x==src.read_text()
    return exe
def methods():
    for kind in ['fixed','metal32','metal32-fixed','metal32-fixed-square','simd']:
        for op in types0:
            yield op,kind+'-row' if 'square' in kind and op=='compare' else kind
def shader_version(op,kind,order):
    x,ref=form(op,1,'attr',order)
    if 'square' in kind:
        x=x.replace('uint i [[thread_position_in_grid]]','uint2 xy [[thread_position_in_grid]]')
        x=x.replace(') {\n',') {\n    uint i=xy.x+8*xy.y;\n')
    return x,ref
def pso(task):
    data=[]
    for op,kind in methods():
        key=f'pso-{op}-{kind}'
        exe=driver_matrix(task,op,kind)
        code,ref=shader_version(op,kind,[0,1,2,3])
        r=run_case(task,key,code,ref,exe)
        z=info(key);b=z['main']
        same=int(info(ident(op,1,'mode-attr'))['main']==b)
        hit=list(detect_more(b))
        print(key,same,len(b),[w[2:4] for j,w,s in hit],flush=True)
        data.append([op,kind,sha(exe.with_suffix('.m')),sha(exe),same,*r,json.dumps(hit)])
    save(logs/'psos.csv','op kind src exe same '+heading+' hits',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    pso(task)
