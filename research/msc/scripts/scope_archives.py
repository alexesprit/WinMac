"""Count only. No execution of shaders without known disjoint resources."""
from scope_census import *
import re
sys.path.insert(0,str(root/'agx/scripts'))
from sync_view import row
def run_archives():
    controls=[x['hash'] for x in csv.DictReader((r/'scope-census.csv').open()) if x['different']=='1' and x['hash']!=fixture]
    files=[]
    for h in controls:
        for v in ['off','on']:
            s=target/f'{h}-{v}.dxil'
            dest=out/('scope-'+s.name)
            shutil.copyfile(s,dest)
            files.append(dest)
    sp.run([sys.executable,root/'msc/scripts/convert.py',*[f.stem for f in files]],check=True)
    with (r/'scope-archives.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('module geometry width tgbytes mode11 mode9 bytes wgAIR atomicAIR prefixTG prefixRendezvous hash'.split())
        for f in files:
            lib=f.with_suffix('.metallib')
            dx=Path(str(f)+'.dis').read_text()
            dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
            width,tg=sp.check_output([a/'archive-panel',*dims,lib],text=True).strip().split(',')
            sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],check=True,stdout=sp.DEVNULL)
            stats=row(out,f.stem)
            w.writerow([f.stem,'x'.join(dims),width,tg,dx.count('@dx.op.barrier(i32 80, i32 11)'),dx.count('@dx.op.barrier(i32 80, i32 9)'),*stats[1:4],*stats[6:8],stats[-1]])
if __name__=='__main__':run_archives()
