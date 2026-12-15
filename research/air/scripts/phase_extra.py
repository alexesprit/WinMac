from phase_lds import *
sys.path.insert(0,str(root/'agx/scripts'))
from sync_view import windows
from distance import offsets
def inspect():
    with (raw/'phase-native.csv').open('w') as f:
        w=csv.writer(f);w.writerow('id mode wgAIR bytes tgCandidates distances'.split())
        for h in [1,2]:
            for mode in ['srv','join','move','both','both2','both4']:
                b=(work/f'h{h}-{mode}.metallib.archive.bin').read_bytes()
                tg=[pc for pc,k,s in windows(b) if k=='tg']
                spans=[i-j for i,j in offsets(b) if i>j]
                row=[h,mode,text(h,mode).count(sync),len(b),len(tg),' '.join(map(str,spans))]
                w.writerow(row)
                print(*row)
def extra(label):
    dims=[(h,35,k,3 if h==1 else 32,s) for h in [1,2] for k,s in [(28,0),(36,0),(64,0),(128,0),(252,0),(256,0),(268,1),(520,1),(520,2),(32,1)]]
    if label=='phase-k':
        dims=[q for q in dims if q[2] in [64,128,256]]
        run(label,['current','srv','both','both2','both4','msl'],dims,7,24,split=True)
    else:
        run(label,['current','srv','join','move','both','both2','both4','msl'],dims,
            modes=(0,5,10,20,30,40),chains=(1,3),split=True)
    audit(label)
if __name__=='__main__':
    for label in sys.argv[1:]:
        if label=='native':inspect()
        elif label in ['phase-k','phase-check']:extra(label)
        else:raise ValueError(label)
