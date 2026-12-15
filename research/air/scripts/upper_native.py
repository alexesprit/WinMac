"""Require strict cache hits. Compare each edited main to its own reserialized control."""
from upper_transfer import *
def native_path(p):return Path(str(p)+'.archive.bin')
def identify(p):
    f=native_path(p)
    st=fields(f.with_suffix('.obj'))
    return [sha(f),f.stat().st_size,st[0],st[3]]
def obtain(mode,h,s,tag):
    dest=scene(h,s,tag);a=Path(str(dest)+'.archive')
    dbg=screens/(dest.stem+'.txt')
    target=native_path(dest)
    if mode=='run' and not dbg.exists():
        command=[root/'msc/artifacts/archive-panel',*geometry(h),dest]
        stamp=sp.check_output(command,text=True)
        sp.run([root/'agx/scripts/extract',a],check=True,stdout=sp.DEVNULL)
        dbg.write_text(stamp)
    width,tg=map(int,dbg.read_text().strip().split(','))
    assert width==32
    assert a.read_bytes().count(target.read_bytes())==1
    q,=[r for r in rows(screens/f'{h}-{s}-build.csv') if r['tag']==tag]
    assert sha(dest)==q['library'] and sha(lib(h,s))==q['original']
    return [h,s,tag,q['count'],width,tg,sha(dest),sha(a),*identify(dest)]
def report(mode):
    result=[]
    for h,s in cases():
        original=identify(lib(h,s))
        ctrl=None
        for tag in plans(h):
            row=obtain(mode,h,s,tag)
            if tag=='copy':ctrl=row
            assert row[4:6]==ctrl[4:6]
            actual=row[8:12];parent=ctrl[8:12]
            result.append([*row,*original,int(original==parent),int(parent==actual),*[actual[i]-parent[i] for i in range(1,4)]])
            if mode=='run':print(h[:4],s,tag,*result[-1][-5:],flush=True)
    save(screens/'native.csv','hash stage tag sites simd shared library archive main bytes regs frame original old_bytes old_regs old_frame identity same delta_bytes delta_regs delta_frame',result,mode)
    print(len(result),Counter((q[2],q[-5],q[-4]) for q in result))
if __name__=='__main__':report(sys.argv[1])
