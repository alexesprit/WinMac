"""One scalar changes while geometry, graph, command size and tile coverage stay fixed."""
from place_grid import *
depthwork=home/'depth';depthraw=out/'depth'
for p in [depthwork,depthraw]:p.mkdir(exist_ok=True)
depths={'zero':(3,1,0,1),'mid':fd.allcases['mid'],'short':fd.allcases['short'],'edge':fd.allcases['edge']}
assert all((m,d,b)==(3,1,1) for m,d,s,b in depths.values())
groups={'primary':['8a7b','87df'],'other':['bc6c','776d']}
class ModelPath:
    def __truediv__(self,s):
        if s.startswith('wide-'):return depthwork/s
        return fd.model.fm/s
def model(task,h,case):
    assert (h,case) in [(gethash(k),c) for ks in groups.values() for k in ks for c in depths]
    if case=='short':
        t,info=fd.model.observe(h,case,0,1024,'audit')
        ref=fd.model.fm;note=fd.model.rm
    else:
        fn=fd.model.observe
        adapter=FunctionType(fn.__code__,dict(fn.__globals__,fm=ModelPath(),rm=depthraw,allcases=depths),argdefs=fn.__defaults__)
        t,info=adapter(h,case,0,1024,task)
        ref=depthwork;note=depthraw
    assert len(t)==3570 and info['writes']==242760 and info['bad']==info['nonuniform']==0
    assert info['extra']==0 and info['end116']<=176 and info['layer74']<=197
    if fd.model.layout(h)[1]:assert info['reductions']>0
    name='wide-'+fd.model.casekey(h,case,0,1024)
    return t,info,ref/name,note/name
def host(task,group):
    fd.model.build('audit')
    result=[]
    for key in groups[group]:
        h=gethash(key)
        for case,(_,_,scale,_) in depths.items():
            table,info,p,r=model(task,h,case)
            records=[row for seq in table.values() for row in seq]
            lens=[hi-lo for _,lo,hi,cut in records]
            result.append([h,case,scale,info['blocks'],info['steps'],info['reductions'],info['writes'],len(table),len(records),
                           sum(v[0] for v in records),max(lens),median(lens),sha(r/'events.csv'),sha(p/'ref-284.bin'),sha(p/'ref-283.bin')])
    save(depthraw/(group+'-cpu.csv'),'hash case scale blocks steps reductions writes sites ranges late maximum median events ref284 ref283',result,task)
if __name__=='__main__' and sys.argv[2]=='cpu':
    host(sys.argv[1],sys.argv[3])
from place_duplicate import checks,meanpair
def dispatch(task,h,case,private,rev):
    table,counts,ref,meta_cpu=model('audit',h,case)
    canonical,=[priv for name,layout,mask,priv in fd.panels() if name==h and mask==0]
    reused=case=='short' and private==canonical
    prior=identity(h,'short',0,canonical)
    if reused:checks('audit',h,case,0,canonical,rev,1)
    tag=f'grid-{h[:4]}-{case}-0-{private}-{rev}-ctrl-msc-heap-1'
    dest,raw=(space,ledger) if reused else (depthwork,depthraw)
    def local(fn):
        return FunctionType(fn.__code__,dict(fn.__globals__,fa=dest,fr=raw,allcases=depths),argdefs=fn.__defaults__)
    names=['stock','heap','base','copy'][::1-2*rev]
    def select(h,k):return library(h,'msc','heap' if k=='copy' else k)
    exe=space/('grid'+str(private));layout=fd.model.fm/(h+'.slots')
    env={'STUDY_COMPARE':str(fd.model.layout(h)[0]),'STUDY_MASK':'0'}
    if task=='run' and not (raw/tag).exists():
        local(fd.invoke)(tag,h,case,names,exe,layout,1024,1,12,private,stagefn=select,env_add=env)
    folder,rec,meta,t,first,post=local(fd.provenance)(tag)
    assert meta['sets']==1 and meta['trials']==12 and meta['groups']==1024
    assert (meta['kinds'],meta['hash'],meta['case'],meta['private'])==(names,h,case,private)
    assert meta['layout']==sha(layout) and meta['exe']==sha(exe)
    assert sha(folder/'msc.list')==sha(fd.fa/prior/'msc.list')
    expected=json.loads((fd.fr/prior/'meta.json').read_text())['env']
    assert expected==dict(meta['env'],STUDY_SCALE=str(depths['short'][2]))
    assert meta['env']==dict(expected,STUDY_SCALE=str(depths[case][2]))
    assert all(meta['env'][k]==v for k,v in env.items())
    z=f'family sampler={env["STUDY_COMPARE"]} payload={4096 if fd.model.layout(h)[1] else 0} mask=00000000'
    assert z in (rec/'run.log').read_text()
    old={int(v['slot']):v['sha'] for v in rows(fd.fr/prior/'images.csv') if v['build']=='msc'}
    checked=[]
    for i,k in enumerate(names):
        p=folder/(k+'.metallib');q=select(h,k)
        assert sha(p)==sha(q)
        src=sections(p);other=sections(q)
        assert all(src[v]==other[v] for v in ['main','prefix','__GPU_METADATA','relocs'])
        for slot in range(281,291):
            gpu=folder/f'gpu-{i}-{slot}.bin'
            digest=sha(gpu)
            assert digest==sha(folder/f'gpu-{names.index("stock")}-{slot}.bin')
            if case=='short':assert digest==old[slot]
            checked.append([k,slot,digest,sha(q),sha(ac.u.native_path(p))])
    save(depthraw/(tag+'-images.csv'),'name slot output lib main',checked,task)
    result=[]
    for slot in range(281,291):
        gpu=folder/f'gpu-{names.index("stock")}-{slot}.bin'
        cpu=ref/f'ref-{slot}.bin'
        diff=fd.errors(cpu.read_bytes(),gpu.read_bytes())
        assert diff[1]==0
        if slot in (283,284):assert diff[2]==0
        result.append([h,case,private,rev,slot,sha(cpu),sha(gpu),*diff])
    save(depthraw/(tag+'-cpu.csv'),'hash case private rev slot cpu gpu n nonfinite large scaled abs',result,task)
    for q in (t,first):
        q['org']=meanpair(q['stock'],q['base'])
        q['new']=meanpair(q['heap'],q['copy'])
    row=[h,case,depths[case][2],sum(map(len,table.values())),private,rev,int(reused),
         fd.med(t['org']),fd.med(t['new']),fd.relative(t['new'],t['org']),fd.relative(first['new'],first['org']),
         fd.relative(t['base'],t['stock']),fd.relative(t['copy'],t['heap']),sum(a>b for a,b in zip(t['org'],t['new'])),sha(rec/'times.csv')]
    print(tag,*row[7:14],flush=True)
    return row,result
def sweep(task,group):
    build('audit');host('audit',group)
    data=[];validation=[]
    for key in groups[group]:
        h=gethash(key)
        for rev in (0,1):
            for case,private in ([*( (c,0) for c in depths),('short',1)])[::1-2*rev]:
                row,items=dispatch(task,h,case,private,rev)
                data.append(row);validation.extend(items)
        for case in depths:
            for slot in range(281,291):
                assert len({v[6] for v in validation if v[0]==h and v[1]==case and v[4]==slot})==1
    save(depthraw/(group+'-device.csv'),'hash case scale intervals private rev reused us1 us2 change stage control1 control2 wins sha',data,task)
    save(depthraw/(group+'-validation.csv'),'hash case private rev slot cpu gpu n nonfinite large scaled abs',validation,task)
if __name__=='__main__' and sys.argv[2]=='gpu':
    sweep(sys.argv[1],sys.argv[3])
