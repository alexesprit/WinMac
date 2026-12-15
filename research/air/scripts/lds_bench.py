"""Test the finite proof on untouched AIR as well as the tagged/SRV variants."""
from lds import *
from shape_sync import text,work,root,run,diag,audit,write
from tile import select
from pathlib import Path
import csv,sys
raw=root/'air/raw'
paths=[('tagged','bound'),('srv','srvbound'),('current','stockbound')]
def build():
    with (raw/'lds-proof.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('h source test index count lo hi limit'.split())
        for h in range(3):
            t=8 if h else 16
            for source,name in paths:
                s=text(h,source)
                before=s.count('call void @air.wg.barrier')
                ir,tips,failed=prove(s,(t,t,1))
                print(h,source,'proven',len(tips),'missed',len(failed),flush=True)
                assert len(tips)==48 and not failed
                for row in tips:w.writerow([h,source,*row])
                assert prove(ir,(t,t,1))[0]==ir
                dst=str(work/f'h{h}-{name}')
                src=str(work/f'h{h}-{source}')
                Path(dst+'.input.ll').write_text(ir)
                write(src,dst,'function(instcombine,simplifycfg,dce)',ir)
                assert Path(dst+'.ll').read_text().count('call void @air.wg.barrier')==before
                if not h and source!='current':
                    loop,_,desc=select(ir,2)
                    assert desc and desc['trips']==8
                    write(src,dst+'2','function(instcombine,simplifycfg,dce)',loop)
def test(label):
    reverse=label.endswith('rev')
    if label.startswith('lds-wide'):
        cases=[(0,m,k,n,0) for m,k,n in [(50,128,32),(200,128,128),(64,256,128),(200,128,32)]]
        variants=['current','tagged','bound','bound2','srv','srvbound','srvbound2','msl']
    else:
        cases=diag()+[(0,50,128,32,0),(1,115,32,3,0),(2,115,32,32,0)]
        variants=['current','stockbound','tagged','bound','srv','srvbound','msl']
    run(label,variants,cases[::-1] if reverse else cases,11,32,modes=(0,5),split=True,reverse=reverse,chains=(1,3))
    audit(label)
def native():
    sys.path.insert(0,str(root/'agx/scripts'))
    from distance import offsets
    from sync_view import windows
    with (raw/'lds-native.csv').open('w') as f:
        w=csv.writer(f);w.writerow('h name bytes back_distances native_tg_candidates barriers fences'.split())
        for h in range(3):
            for k in ['current','stockbound','tagged','bound','srv','srvbound']+([] if h else ['bound2','srvbound2']):
                main=(work/f'h{h}-{k}.metallib.archive.bin').read_bytes()
                s=text(h,k)
                spans=[i-t for i,t in offsets(main) if i>t]
                row=[h,k,len(main),' '.join(map(str,spans)),sum(name=='tg' for _,name,_ in windows(main)),
                    s.count('call void @air.wg.barrier'),s.count('call void @air.fence_texture_buffer')]
                w.writerow(row);print(*row)
def aligned():
    for src,name in [('view-bounded-relaxed-local','view'),('scope-dx-typed','scope'),('stock-exact','stock')]:
        path=work.parent/src
        s=next(p.read_text() for ext in ['.ll','.original.ll'] if (p:=Path(str(path)+ext)).exists())
        ir,tips,miss=prove(s,(16,16,1))
        assert len(tips)==48 and not miss
        for f in [1,2]:
            data=ir
            if f==2:
                data,_,info=select(ir,2)
                assert info and info['trips']==8
            dst=str(work.parent/f'lds-{name}{f}')
            Path(dst+'.input.ll').write_text(data)
            write(str(path),dst,'function(instcombine,simplifycfg,dce)',data)
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op=='native':native()
        elif op=='aligned':aligned()
        elif op in ['lds','lds-rev','lds-wide','lds-wide-rev']:test(op)
        else:raise ValueError(op)
