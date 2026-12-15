from module_build import d,r,root,sys,sp
from shapes import sha
import csv,struct
source=root/'direct/src/any.metal'
def build():
    for i in range(4):
        lib=d/f'any{i}.air'
        sp.run(['metal','-c','-std=metal4.0',f'-DVARIANT={i}','-fmodules-cache-path='+str(d/'modules'),source,'-o',lib],check=True)
        sp.run(['metal-opt','-S',lib,'-o',lib.with_suffix('.ll')],check=True)
def run(device):
    with (r/'any-controls.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['variant','ballot','any','all','bytes','sha','errors'])
        for i in range(4):
            lib=d/f'any{i}.archive';out=d/f'any{i}.bin'
            if device:
                for mode in ['write','load']:
                    q=sp.run([root/'agx/artifacts/probe',source,'test',str(i),lib,mode],capture_output=True)
                    (d/f'any{i}-{mode}.log').write_bytes(q.stderr)
                    q.check_returncode()
                    if mode=='write':out.write_bytes(q.stdout)
                    else:assert q.stdout==out.read_bytes()
                sp.run([root/'agx/scripts/extract',lib],check=True,stdout=sp.DEVNULL)
            b=out.read_bytes();assert len(b)==64*32
            words=struct.unpack('<512I',b)
            # Group 0 contains a value below 17. Group 1 is entirely above
            # 32, but loses key 41 when lane 8 exits.
            vals=[(0xcccccccc if i>=2 and j%4==0 else 1 if j<32 else 2 if i>=2 else 6) for j in range(64)]
            want=vals+[0xcccccccc]*448
            bad=sum(x!=y for x,y in zip(words,want))
            text=(d/f'any{i}.ll').read_text()
            main=d/f'any{i}.archive.bin'
            ops=[sum('call ' in x and f'@air.simd_{key}' in x for x in text.splitlines()) for key in ['ballot','any','all']]
            w.writerow([i,*ops,main.stat().st_size,sha(main),bad])
            print(i,ops,main.stat().st_size,bad)
            assert not bad
if __name__=='__main__':
    for cmd in sys.argv[1:]:
        if cmd=='build':build()
        elif cmd in ('device','check'):run(cmd=='device')
        else:raise ValueError(cmd)
