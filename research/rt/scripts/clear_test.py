"""Does a proven local traversal still pay for the owner branch and mask construction?
Controlled ablation on synthetic kernels only. The safety limit is unchanged."""
from mask_fixture import *
from model_check import check as audit
def build():
    for tag,_ in controls():
        src=d/tag
        text=src.with_suffix('.ll').read_text()
        for mode in ['skip','clear','both']:
            alt,w=rewrite(text)
            assert len(w)==1
            if mode in ['skip','both']:
                old='br i1 %63, label %64, label %149'
                assert alt.count(old)==1
                alt=alt.replace(old,'br i1 true, label %64, label %149')
            if mode in ['clear','both']:
                assert alt.count('%cleared = xor i32 %61, %56')==1 and alt.count('%last = icmp eq i32 %56, %61')==1
                alt=alt.replace('  %57 = icmp eq','  %sub = add i32 %56, -1\n  %rest = and i32 %sub, %56\n  %57 = icmp eq')
                alt=alt.replace('%cleared = xor i32 %61, %56','%cleared = or i32 %rest, 0').replace('%last = icmp eq i32 %56, %61','%last = icmp eq i32 %rest, 0')
            write(str(src),str(src)+'_'+mode,'verify',alt)
def programs():
    return [str(d/(n+mode+'.metallib')) for n in ['maskmodel_01','maskmodel_10'] for mode in ['','_lane','_skip','_clear','_both']]
if __name__=='__main__':
    if 'build' in sys.argv:build()
    if 'run' in sys.argv:mask_run.run(sys.argv[2],programs()[::(-1 if 'reverse' in sys.argv else 1)])
    if 'check' in sys.argv:audit([r/'clear-fwd',r/'clear-rev'],'mask-clear.csv')
