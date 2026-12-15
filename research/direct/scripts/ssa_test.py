"""First gate. Compare the synthetic GFX10 programs with both CPU and saved MSC."""
from module_build import *
import lds_controls as ref
from hashlib import sha256
import struct,csv
def controls(device=False):
    with (r/'module-controls.csv').open('w') as out:
        report=csv.writer(out)
        report.writerow('case pattern nwords mismatch guard_ok same_msc archive_bytes msc_bytes same_main'.split())
        for t in (64,128):
            for mode in ('off','fixed'):
                stem=f'mixed-{t}-{mode}'
                arc=d/(stem+'.archive')
                assert (d/(stem+'.gfx')).read_bytes()==(ref.d/(stem+'.gfx')).read_bytes()
                if device:
                    for j,(key,addr) in enumerate(ref.inputs()):
                        task=sp.run([ref.d/'probe',d/(stem+'.metallib'),'main',str(t),arc,'load' if j else 'write'],
                            input=struct.pack('<192I',*addr),stdout=sp.PIPE,stderr=sp.PIPE)
                        (d/f'{stem}-{key}.log').write_bytes(task.stderr)
                        task.check_returncode()
                        (d/f'{stem}-{key}.bin').write_bytes(task.stdout)
                    sp.run([root/'agx/scripts/extract',arc],check=True,stdout=sp.DEVNULL)
                main=(d/(arc.name+'.bin')).read_bytes()
                prev=(ref.d/(arc.name+'.bin')).read_bytes()
                for key,addr in ref.inputs():
                    path=f'{stem}-{key}.bin'
                    b=(d/path).read_bytes()
                    n=t*8
                    assert len(b)==(n+8)*4
                    guard=b[-32:]==b'\xcc'*32
                    got=struct.unpack(f'<{n}I',b[:-32])
                    bad=sum(a!=b for a,b in zip(got,ref.answer(t,addr)))
                    saved=b==(ref.d/path).read_bytes()
                    report.writerow([stem,key,n,bad,int(guard),int(saved),len(main),len(prev),int(main==prev)])
                    assert guard and saved and not bad,(stem,key,bad)
                print(stem,'PASS',len(main),len(prev),'identical main',main==prev)
if __name__=='__main__':
    if sys.argv[1:] in [['device'],['check']]:controls(sys.argv[1]=='device')
    else:raise ValueError(sys.argv)
