"""Checked batch runs on synthetic bindings. Restrict mask selectors to
the tested words even when the CPU interpreter accepts a larger range."""
from family_trial import *
import family_cpu as model
from whole_device import errors
def driver():
    text=host().replace('#include "whole_data.hpp"','#include "model/wide.hpp"')
    text=model.replace(text,'if(j==7)d.compareFunction','if(j==in.compare)d.compareFunction')
    return model.replace(text,'    auto cb=[dev newBufferWithBytes:in.classes.data()',r'''    if(!in.extra.empty()){
        auto bits=[dev newBufferWithBytes:in.extra.data() length:in.extra.size()*sizeof(V) options:0];
        auto desc=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatRGBA32Uint
              width:in.extra.size() resourceOptions:0 usage:MTLTextureUsageShaderRead];
        auto view=[bits newTextureWithDescriptor:desc offset:0 bytesPerRow:bits.length];
        check(view!=nil,@"typed 21");[keep addObject:bits];[keep addObject:view];
        h[21]={bits.gpuAddress,view.gpuResourceID._impl,bits.length};
    }
    fprintf(stderr,"family sampler=%u payload=%zu mask=%08x\n",in.compare,in.extra.size(),in.mask);
    auto cb=[dev newBufferWithBytes:in.classes.data()''')
def authorize(h,case,mask,n=1024):
    cmp,extra,*ids=model.layout(h)
    assert mask in [0,1] and (not mask or extra)
    table,info=model.observe(h,case,mask,n,'audit')
    assert info['bad']==info['nonuniform']==0 and info['layer74']<=197
    if extra:
        assert info['reductions']>0 and bool(info['extra'])==bool(mask)
        assert info['end116']<=176
    if n==1024:assert len(table)==3570
    return table,dict(STUDY_MASK=str(mask),STUDY_COMPARE=str(cmp))
def compare_cpu(tag,h,case,mask,mode):
    modelkey='wide-'+model.casekey(h,case,mask,1024)
    ref=model.fm/modelkey
    dest=fa/tag;log=fr/tag
    meta=json.loads((log/'meta.json').read_text())
    idx=meta['kinds'].index('msc')
    result=[]
    for slot in range(281,291):
        cpu=ref/f'ref-{slot}.bin';device=dest/f'gpu-{idx}-{slot}.bin'
        count=cpu.stat().st_size//4
        result.append([tag,slot,count,*errors(cpu.read_bytes(),device.read_bytes()),sha(cpu),sha(device)])
    store_table(log/'host.csv','tag slot floats differing nonfinite over_1e4 max_scaled max_abs host msc',result,mode)
    print('vs host',tag,sum(r[3] for r in result),sum(r[4] for r in result),sum(r[5] for r in result),max(r[6] for r in result),flush=True)
    return result
def execute(h,case,mask,private,mode,rounds=8):
    tag=f'grid-{h[:4]}-{case}-{mask}-{private}'
    table,env=authorize(h,case,mask)
    kinds=order(private);exe=fa/f'grid{private}'
    rec=fr/tag
    if mode=='run' and not rec.exists():
        invoke(tag,h,case,kinds,exe,model.fm/(h+'.slots'),1024,1,rounds,private,env_add=env)
    meta=json.loads((rec/'meta.json').read_text())
    flags=f'family sampler={env["STUDY_COMPARE"]} payload={4096 if model.layout(h)[1] else 0} mask={mask:08x}'
    assert flags in (rec/'run.log').read_text()
    assert (meta['hash'],meta['groups'],meta['sets'],meta['trials'],meta['case'],meta['kinds'])==(h,1024,1,rounds,case,kinds)
    assert meta['exe']==sha(exe) and meta['layout']==sha(model.fm/(h+'.slots'))
    assert all(meta['env'][k]==v for k,v in env.items())
    assert sha(fa/tag/'msc.list')==sha(out/'order0-776d-0/msc.list')
    hostrows=compare_cpu(tag,h,case,mask,mode)
    return check(tag,table,mode),hostrows
def panels():
    for j,h in enumerate(family):
        yield (h,'short',0,j%2)
        if model.layout(h)[1]:yield (h,'short',1,j%2)
def batch(mode,names=()):
    assert (fa/'grid.mm').read_text()==driver()
    model.build('audit')
    results=[];hostdata=[]
    for h,case,mask,private in panels():
        if names and not any(h.startswith(prefix) for prefix in names):continue
        data,cmp=execute(h,case,mask,private,mode)
        results.extend(data);hostdata.extend(cmp)
    if not names:
        store_table(fr/'grid.csv','tag hash case private build equal ranges voxels us producer consumer paired_path paired_msc native post',results,mode)
        store_table(fr/'host.csv','tag slot floats differing nonfinite over_1e4 max_scaled max_abs host msc',hostdata,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('grid',driver())
    else:batch(sys.argv[1],sys.argv[2:])
