"""Does ordinary dynamic threadgroup-size specialization change the observed results?
No archive substitutions. Generate four fresh offline versions and compare 16/32/64 threads."""
from tt_shapes import *
from pathlib import Path
import itertools
xy=len(sys.argv)>2 and sys.argv[2]=='xy'
name='xy' if xy else 'ts'
src=root/('agx/src/tt_xy.metal' if xy else 'agx/src/tt_size.metal');ml=e/(name+'.metallib')
def host():
    s=driver()
    s=s[:s.index('        unsigned variant')] + '''        auto library=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
        check(library!=nil,@"load AIR",error);
''' +s[s.index('        MTLComputePipelineDescriptor *pipeline'):]
    s=s.replace('            pipeline.binaryArchives',r'''            unsigned kind=getenv("TEST_SHAPES")[j-4]-'0';
            pipeline.maxTotalThreadsPerThreadgroup=kind?kind*16:64;
            pipeline.requiredThreadsPerThreadgroup=kind?MTLSizeMake(kind*16,1,1):MTLSizeMake(0,0,0);
            pipeline.binaryArchives''')
    s=s.replace('state.maxTotalThreadsPerThreadgroup>=64','state.maxTotalThreadsPerThreadgroup>=16')
    s=s.replace('        [encoder dispatchThreadgroups:MTLSizeMake(1, 1, 1) threadsPerThreadgroup:MTLSizeMake(64, 1, 1)];',r'''        unsigned idx=pass?states.count-1-j:j;
        unsigned width=16*(getenv("TEST_DISPATCH")[idx]-'0');
        assert(width==16||width==32||width==64);
        assert(state.maxTotalThreadsPerThreadgroup>=width);
        [encoder dispatchThreadgroups:MTLSizeMake(64/width, 1, 1) threadsPerThreadgroup:MTLSizeMake(width, 1, 1)];''')
    assert 'TEST_DISPATCH' in s
    if xy:
        s=s.replace('kind?kind*16:64','64').replace('MTLSizeMake(kind*16,1,1)','MTLSizeMake(kind*16,4/kind,1)')
        s=s.replace('MTLSizeMake(64/width, 1, 1)','MTLSizeMake(1, 1, 1)').replace('MTLSizeMake(width, 1, 1)','MTLSizeMake(width, 64/width, 1)')
    return s
def reject(mode):
    script=e/'ts16-reject.mtlp-json';log=l/'ts16-reject.log'
    d=dict(compute_function='test',max_total_threads_per_threadgroup=64,required_threads_per_threadgroup=[16,1,1])
    cfg=dict(pipelines=dict(compute_pipelines=[d]))
    if mode=='build' and not log.exists():
        script.write_text(json.dumps(cfg))
        assert compiler(ml,script,e/'ts16-reject.gpu',[],log)
    meta=json.loads(log.with_suffix('.json').read_text())
    assert meta['status'] and meta['input']==sha(ml) and meta['script']==sha(script)
    assert json.loads(script.read_text())==cfg and 'must match' in log.read_text()
def prepare(mode):
    p=e/(name+'.mm')
    if mode=='build':
        p.write_text(host())
        sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',e/name],check=True)
        if not ml.exists():sp.run(['metal','-target','air64-apple-macosx26.6','-fmodules-cache-path='+str(a/'module-cache'),src,'-o',ml],check=True)
    assert p.read_text()==host()
    if not xy:reject(mode)
    paths={};records=[]
    for width in (0,16,32,64):
        out=e/f'{name}{width}.gpu';script=out.with_suffix('.mtlp-json');log=l/(out.stem+'.log')
        d=dict(compute_function='test',max_total_threads_per_threadgroup=64 if xy else (width or 64))
        if width:d['required_threads_per_threadgroup']=[width,64//width if xy else 1,1]
        cfg=dict(pipelines=dict(compute_pipelines=[d]))
        if mode=='build' and not out.exists():
            script.write_text(json.dumps(cfg))
            assert not compiler(ml,script,out,[],log)
            extract(out)
        assert json.loads(script.read_text())==cfg and json.loads(log.with_suffix('.json').read_text())['input']==sha(ml)
        paths[width]=out
        raw=out.with_suffix('.bin')
        records.append([width,raw.stat().st_size,sha(raw),sha(out),sha(src),sha(ml)])
    save(l/(name+'-archives.csv'),'shape bytes main archive source library',records,'run' if mode=='build' else 'audit')
    print([(q[0],q[1],q[2][:12]) for q in records])
    return paths
def expected(width):
    model=[0xcccccccc]*512
    for i in range(64):
        model[i*8:i*8+4]=[width,19*(i+1) if width==64 else ((i+1)^(width*231)),i,i%width]
    return model
def size(mode):
    db=prepare(mode)
    if mode=='build':return
    records=[]
    for i,seq in enumerate(itertools.permutations([0,16,32,64])):
        steps=[(shape,d) for shape in seq for d in ([shape] if shape else [16,32,64])]
        stem=l/f'{name}-panel{i}';stream=stem.with_suffix('.out')
        if mode=='run' and not stream.exists():
            with stream.open('wb') as buf,stem.with_suffix('.log').open('w') as err:
                sp.run([e/name,ml,'test','0',*[db[t] for t,u in steps]],check=True,timeout=45,stdout=buf,stderr=err,
                       env=dict(os.environ,TEST_SHAPES=''.join(str(k//16) for k,m in steps),TEST_DISPATCH=''.join(str(m//16) for k,m in steps)))
        b=stream.read_bytes()
        assert len(b)==4096*len(steps)
        for j,(kind,k) in enumerate(steps+steps[::-1]):
            data=struct.unpack_from('<512I',b,2048*j)
            errors=[idx%8 for idx,(x,y) in enumerate(zip(data,expected(k))) if x!=y]
            records.append([i,j,seq[0],kind,k,len(errors),sum(k>=4 for k in errors),*data[:4],sha(stream)])
    save(l/(name+'.csv'),'order dispatch first required width errors guard size expression flattened local stream',records,mode)
    print(len(records),'outputs',len([r for r in records if r[5]]),'mismatched',sum(r[5] for r in records),'words')
if __name__=='__main__':size(sys.argv[1])
