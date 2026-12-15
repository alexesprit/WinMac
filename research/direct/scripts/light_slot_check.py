"""Direct graph permutation controls plus independent byte-for-byte replay joins."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'air/scripts'))
import slot_evidence as e
sys.path.insert(0,str(root/'agx/scripts'))
from selector_fields import select_site
import base_parse as bp
from select_layout import directory
from collections import Counter
import re,json
ir=root/'direct/artifacts/slots'
out=root/'direct/raw/slots'
def compare(task):
    records=[];sites=[];extras=[]
    masks=[]
    for k in e.lighting:
        for arm in ['direct','bound']:
            original=e.object_of(k,arm)['__GPU_LD_MD']
            actual=e.lp.ac.u.info(e.lp.ac.u.native_path(e.libs/e.library(k+'-'+arm).name).with_suffix('.obj'))['__GPU_LD_MD']
            orig=directory(original)
            loaded=directory(actual)
            assert orig[2]==loaded[2]==(15 if arm=='bound' else 0)
            masks.append([k,arm,orig[1],loaded[1],loaded[2],int(original==actual)])
        z=e.object_of(k,'bound');a=z['main'];q=bp.view(z['__GPU_METADATA'])
        pos,=[p for kind,idx,p,flag in q if idx==48 and kind==5]
        assert directory(z['__GPU_LD_MD'])[2]==15
        src=(ir/(k+'-bound-final.ll')).read_text()
        calls=Counter(('compare' if op.startswith('compare') else 'sample',int(idx))
            for op,idx in re.findall(r' = call [^\n]*@air\.sample_(\w+)\.[^\n]*? %static(\d+),',src))
        found={j:v for j in range(0,len(a)-7,2) if (v:=select_site(a,j,pos))}
        pcs=None
        for mask in (1,2,3):
            mode='xor'+str(mask)
            txt=(ir/(k+'-'+mode+'-final.ll')).read_text()
            normalized=src
            for t in range(4):
                p=f'i32 {t+5}, !"air.sampler", !"air.location_index", i32 '
                assert normalized.count(p+str(t)+',')==1
                normalized=normalized.replace(p+str(t)+',',p+str(t^mask)+',')
            assert normalized==txt
            y=e.object_of(k,mode);b=y['main']
            assert all(z[m]==y[m] for m in ('prefix','__GPU_METADATA','__GPU_LD_MD','relocs'))
            diff=[j for j,(x,v) in enumerate(zip(a,b,strict=True)) if x!=v]
            assert all(a[j]^b[j]==mask for j in diff)
            witnessed=[j-5 for j in diff]
            if pcs is None:pcs=witnessed
            assert pcs==witnessed
            signature=Counter((found[j].operation,found[j].sampler_rank) for j in witnessed)
            assert calls==signature,(calls,signature)
            records.append([k,mode,len(diff),len(found),len(found)-len(witnessed),e.sha(a),e.sha(b)])
        for j,v in found.items():
            entry=[k,j,a[j:j+8].hex(),v.operation,v.sampler_rank]
            (sites if j in pcs else extras).append(entry)
    assert len(sites)==241 and len(extras)==2
    e.write(out/'differential.csv','program mode proven scan extra base donor',records,task)
    for name,results in [('sites',sites),('extras',extras)]:
        e.write(out/(name+'.csv'),'program pc window op rank',results,task)
    e.write(out/'masks.csv','program mode isolated replay mask same',masks,task)
    print('differential',len(sites),len(extras))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    e.compare(task,'direct',e.lighting,['direct','bound'])
    e.paired(task,[('bound-first','bound-second','bound')],'direct')
    compare(task)
