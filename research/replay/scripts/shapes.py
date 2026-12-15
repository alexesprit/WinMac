"""Prepare new tagged, AIR and stock profiles for the saved frequency table.
Use the previous native-abc hardware harness for the non-PR58 layouts.
No game or runtime code is launched.
"""
from pathlib import Path
from collections import Counter
import os,sys,subprocess as sp,hashlib,csv,shutil,json
root=Path(__file__).resolve().parents[2]
old=Path(os.getenv('STUDY_ABC',Path.home()/'Library/Application Support/orca/chat-scratch/08b545c5672523363ba3e275c86b4828/native-abc'))
p=root/'replay/artifacts'
work=p/'shapes'
raw=root/'replay/raw/shapes'
for d in (work,raw):d.mkdir(exist_ok=True)
ids=['f8425d3c03df62a0','e4576c6eca0f8ce3','0709e8356abd9082']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def inputs():
    for name,value in [('bench.m','cf5295dd1b274bc4071f3bba5bb66850d9d943f343197d148359e3ef99682a2e'),
                       ('matrix.metal','da7300d059c7e949e52eb649b0ff6c656e39e3aafc434cc64a21da119d52bf12'),
                       ('frequency.csv','dcaa642cf0cbe732ee007da71113f088ab184f29f4181ccdbc5e17d4f7b5069d')]:
        if not (work/name).exists():shutil.copyfile(old/name,work/name)
        assert sha(work/name)==value
    source=list(csv.DictReader((work/'frequency.csv').open()))
    counts=Counter();frames=Counter()
    for item in source:
        frame,h,m,k,n,s,num=map(int,item.values())
        assert s==0 and k==(128 if h==0 else 32) and n in [[32,128],[3],[32]][h]
        counts[h,m,k,n,s]+=num
        frames[frame]+=num
    assert len(frames)==24 and len(counts)==68 and sum(counts.values())==2592
    with (raw/'counts.csv').open('w') as f:
        log=csv.writer(f);log.writerow('h m k n slice count'.split())
        for q,num in sorted(counts.items()):log.writerow([*q,num])
    print('frequency',len(frames),'frames',len(source),'rows')
    for h in range(3):
        values=[(v,q) for q,v in counts.items() if q[0]==h]
        print(h,len(values),sum(x[0] for x in values),max(values))
    return counts

def emit():
    sys.path.insert(0,str(root/'msc/scripts'))
    from scope_build import run
    stock=root/'direct/artifacts/cargo/debug/matrix'
    tagged=root/'msc/artifacts/demand/target/debug/examples/matrix'
    with (raw/'emit.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('id hash variant dxil sha256'.split())
        for h,code in enumerate(ids):
            fixture=Path.home()/'WinMac/reports/compiler-next/containers'/(code+'.cdxil')
            tmp=work/f'emit{h}'
            (tmp/'runner').mkdir(exist_ok=True,parents=True)
            holder=tmp/'replay/artifacts';holder.mkdir(exist_ok=True,parents=True)
            sp.run([stock,fixture],cwd=tmp/'runner',check=True)
            for v,label in enumerate(['signed','tagged']):
                sp.run([tagged,fixture,holder/(label+'.dxil')],cwd=tmp,check=True,
                       env=dict(os.environ,STUDY_DEMAND=str(v),STUDY_TRACE='1'))
            (raw/f'scope{h}.txt').write_text(run(code,holder/'scope.dxil','disjoint',True))
            for k,ref in zip(['current','signed','tagged','scope'],['current','dselect','demand','scope-dx']):
                src=holder/(k+'.dxil');dest=work/f'h{h}-{k}.dxil'
                if h==0:assert src.read_bytes()==(p/(ref+'.dxil')).read_bytes()
                if dest.exists():assert sha(dest)==sha(src)
                else:shutil.copyfile(src,dest)
                w.writerow([h,code,k,src.stat().st_size,sha(src)])
                if h==0:
                    for ext in ['.metallib','.dxil.dis','-typed.original.ll']:
                        shutil.copyfile(p/(ref+ext),work/('h0-'+k+ext))
def convert():
    text=(root/'msc/scripts/convert.py').read_text()
    text=text.replace('base=Path(__file__).resolve().parents[2]','base=Path('+repr(str(root))+')')
    text=text.replace("folder=base/'replay/artifacts'","folder=base/'replay/artifacts/shapes'")
    script=work/'convert.py';script.write_text(text)
    sources=sorted(v.stem for v in work.glob('h*.dxil') if not v.name.startswith('h0-'))
    assert len(sources)==8
    # The guard refuses the two 8x8 shaders here. Keep identical variants out of timing.
    for h in [1,2]:
        assert sha(work/f'h{h}-scope.dxil')==sha(work/f'h{h}-tagged.dxil')
        sources.remove(f'h{h}-scope')
    sp.run([sys.executable,script,*sources],check=True)
def passes():
    sys.path.insert(0,str(root/'air/scripts'))
    from tile import select
    from passes import write
    for h in range(3):
        s=str(work/f'h{h}-')
        if h==0:
            for ext in ['.metallib','.ll']:
                shutil.copyfile(p/('stock-exact'+ext),s+'air'+ext)
        elif not Path(s+'air.metallib').exists():
            sp.run([root/'air/scripts/py',root/'air/scripts/stock_demand.py',s+'current',s+'air'],check=True)
        for k in ['air','tagged','scope']:
            if h and k=='scope':continue
            src=s+k
            text=Path(src+('.ll' if k=='air' else '-typed.original.ll')).read_text()
            new,stats,desc=select(text)
            print(h,k,stats,desc)
            if desc:
                write(src,src+'2','verify',new)
                if h==0:
                    name={'air':'stock-exact','tagged':'scope-off','scope':'scope-dx'}[k]
                    print('previous build same',sha(Path(src+'2.metallib'))==sha(p/(name+'-tile2.metallib')))
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op in ['inputs','emit','convert','passes']:globals()[op]()
        else:raise ValueError(op)
