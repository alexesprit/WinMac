"""Apply the existing offline compile procedure unchanged to controlled unary shaders."""
from elementary_edits import *
from pathlib import Path
import shutil
import json
import types
def driver(folder):
    src=Path(__file__).with_name('cross.py').read_text().split('w=csv.writer(sys.stdout)')[0]
    m=types.ModuleType('cross')
    exec(src,m.__dict__)
    m.out=folder
    m.D=Path(shutil.which('metal-nt')).parent
    folder.mkdir(exist_ok=True)
    return m
def run():
    job=driver(d/'cross')
    db=catalog()
    report=r/'cross.csv'
    done={row['name'] for row in csv.DictReader(report.open())} if report.exists() else set()
    with report.open('a',buffering=1) as output:
        job.w=csv.writer(output)
        if not output.tell():job.w.writerow('name input runtime g17g g17s same_arch same_runtime'.split())
        for n in db:
            if n in done:continue
            ar=(d/(n+'.archive')).read_bytes()
            _,_,p,size,_=struct.unpack_from('>5I',ar,8)
            assert ar[p:p+4]==b'MTLB' and struct.unpack_from('<Q',ar,p+16)[0]==size
            lib=job.out/(n+'.metallib');lib.write_bytes(ar[p:p+size])
            job.compile_one(n,lib,'test',program(n))
    print(Counter((x['same_arch'],x['same_runtime']) for x in csv.DictReader(report.open())))
if __name__=='__main__':run()
