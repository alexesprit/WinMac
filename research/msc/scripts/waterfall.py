"""Synthetic two-level sampler/image selection on the normal MSC descriptor heap."""
from waves import *
import csv,statistics
names=['nested','inner','direct','branch']
source=root/'msc/src'
def make():
    for k,n in enumerate(names):
        sp.run([dx,'-T','cs_6_6','-E','main','-Fo',d/('wf_'+n+'.dxil'),source/'waterfall.hlsl','-O3','-D',f'MODE={k}'],env=dict(os.environ,DXC_LIB=str(dll)),check=True)
def convert():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*('wf_'+n for n in names)],check=True)
def build():
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal',source/'waterfall.m','-o',d/'waterfall'],check=True)
def run(label,variants):
    path=root/'msc/raw'/label
    path.mkdir()
    libs=[d/('wf_'+n+'.metallib') for n in variants]
    with (path/'samples.csv').open('w') as log,(path/'run.log').open('w') as err:
        sp.run([d/'waterfall',*libs],env=dict(os.environ,DEST=str(path)),stdout=log,stderr=err,check=True)
    with (path/'archives.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
    rows=list(csv.DictReader((path/'samples.csv').open()))
    with (path/'summary.csv').open('w') as log:
        w=csv.writer(log)
        w.writerow(['case','name','median_us','max_errors','guards','main_B'])
        for key in dict.fromkeys(row['case'] for row in rows):
            summary=[key]
            for n,l in zip(variants,libs):
                group=[row for row in rows if row['name']=='wf_'+n and row['case']==key]
                elapsed=statistics.median(float(row['us']) for row in group if int(row['trial'])>=2)
                errors=max(int(row['errors']) for row in group)
                guards=max(int(row['guards']) for row in group)
                assert not guards
                w.writerow([key,n,elapsed,errors,guards,Path(str(l)+'.archive.bin').stat().st_size])
                summary.append(f'{n} {elapsed:.2f}/{errors}')
            print(*summary,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run':run(sys.argv[2],sys.argv[3:] or names)
    else:dict(make=make,build=build,convert=convert)[sys.argv[1]]()
