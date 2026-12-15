"""Apply the measured conservative filter to a read-only copy of the 131 AIR modules."""
from mask_density import *
from check_cfg import compare
tag='three4'
folder_out=a/'density'
folder_out.mkdir(exist_ok=True)
def items():
    return list(csv.DictReader((r/'mask-selected.csv').open()))
def generate():
    with (r/'density-selection.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash sites count sha'.split())
        for row in items():
            h=row['hash']
            text=file(h,'-typed.original.ll').read_text()
            value,witness=choose(text,tag)
            sites=[q[0] for q in witness]
            assert sites==row['sites'].split(),(h,sites,row)
            if not sites:
                assert value==text
                w.writerow([h,'',0,row['original']]);continue
            p=folder_out/h
            write(str(folder(h)/h),str(p),'verify',value)
            actual=p.with_suffix('.ll').read_text()
            n=len(sites)
            for op,num in [('popcount.i32',n*2),('simd_max.u.i32',n),('simd_broadcast_first.u.i32',-n),('simd_or.u.i32',0)]:
                marker='call i32 @air.'+op+'('
                assert actual.count(marker)-text.count(marker)==num
            assert choose(actual,tag)==(actual,[])
            compare(actual,True,h)
            w.writerow([h,' '.join(sites),n,sha(p.with_suffix('.metallib'))])
def archive():
    records={x['hash']:x for x in csv.DictReader((r/'series.csv').open())}
    rows=list(csv.DictReader((r/'density-selection.csv').open()))
    assert len(rows)==131 and sum(int(x['count']) for x in rows)==85
    target=r/'density-native.csv'
    seen={x['hash'] for x in csv.DictReader(target.open())} if target.exists() else set()
    with target.open('a',buffering=1) as fp:
        w=csv.writer(fp)
        if not fp.tell():w.writerow('hash count original bytes delta width tg library archive native'.split())
        for row in rows:
            h=row['hash']
            if row['count']=='0' or h in seen:continue
            lib=folder_out/(h+'.metallib')
            info=records[h]
            assert sha(lib)==row['sha']
            width,tg=sp.check_output([root/'msc/artifacts/archive-panel',*info['geometry'].split('x'),lib],text=True).strip().split(',')
            assert width=='32' and tg=='0'
            ar=Path(str(lib)+'.archive')
            sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
            body=Path(str(ar)+'.bin')
            count=body.stat().st_size
            w.writerow([h,row['count'],info['agx'],count,count-int(info['agx']),width,tg,row['sha'],sha(ar),sha(body)])
if __name__=='__main__':
    if 'build' in sys.argv:generate()
    if 'archive' in sys.argv:archive()
