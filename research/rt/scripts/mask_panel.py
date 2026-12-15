"""Retain and archive qualified AIR variants. Never dispatch profile inputs."""
from mask_edit import *
panel=a/'mask-panel';panel.mkdir(exist_ok=True)
actions=['broadcast','lane']
def programs():
    f=r/'mask-selected.csv'
    seen={x['hash'] for x in csv.DictReader(f.open())} if f.exists() else set()
    with f.open('a',buffering=1) as log:
        w=csv.writer(log)
        if not log.tell():w.writerow('hash count original candidate sites'.split())
        for h in hot:
            if h in seen:continue
            src=file(h,'-typed.original.ll')
            text=src.read_text()
            old=sha(file(h,'.metallib'))
            same=old
            model=None
            for tag in ['lane','broadcast']:
                s,matched=rewrite(text,tag)
                if model is None:model=matched
                else:assert matched==model
                if not matched:
                    assert s==text
                    break
                out=str(panel/(h+'-'+tag))
                write(str(folder(h)/h),out,'verify',s)
                after=Path(out+'.ll').read_text()
                assert text.count('call i32 @air.simd_broadcast_first.')-after.count('call i32 @air.simd_broadcast_first.')==len(matched)
                assert text.count('call i32 @air.simd_or.')-after.count('call i32 @air.simd_or.')==(2*len(matched) if tag=='lane' else 0)
                if tag=='lane':same=sha(Path(out+'.metallib'))
            w.writerow([h,len(model),old,same,' '.join(x[0] for x in model)])
def archive_changes():
    orig={x['hash']:x for x in csv.DictReader((r/'series.csv').open())}
    dest=r/'mask-native.csv'
    done={(x['hash'],x['action']) for x in csv.DictReader(dest.open())} if dest.exists() else set()
    with dest.open('a',buffering=1) as log:
        w=csv.writer(log)
        if not log.tell():w.writerow('hash action loops width tg_size orig_bytes new_bytes delta_bytes same libhash codehash'.split())
        for q in csv.DictReader((r/'mask-selected.csv').open()):
            h=q['hash']
            if q['count']=='0':continue
            for tag in actions:
                if (h,tag) in done:continue
                lib=panel/(h+'-'+tag+'.metallib')
                info=orig[h]
                dims=info['geometry'].split('x')
                width,tg=sp.check_output([root/'msc/artifacts/archive-panel',*dims,lib],text=True).strip().split(',')
                assert width=='32' and tg=='0'
                sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],stdout=sp.DEVNULL,check=True)
                body=Path(str(lib)+'.archive.bin')
                before=sha(file(h,'.metallib.archive.bin'))
                assert before==info['nativehash']
                count=body.stat().st_size
                w.writerow([h,tag,q['count'],width,tg,info['agx'],count,count-int(info['agx']),sha(body)==before,sha(lib),sha(body)])
                print(h,tag,count,flush=True)
if __name__=='__main__':
    if 'build' in sys.argv:programs()
    if 'archive' in sys.argv:archive_changes()
