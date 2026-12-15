"""Add a cleaned MSC control and an independent native MSL reference for the probes."""
from rt_graph import *
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
from rt_oracle import audit
names=['rtcase','rtquad','rtline','rtlevel']
def libs(tag):
    return [tag,tag+'-cleanup',tag+('-rt' if tag in ['rtline','rtlevel'] else '-fixed'),tag+'-msl']
def build():
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',root/'direct/src/rt_host.m','-o',a/'host'],check=True)
    for mode,tag in enumerate(names):
        src=root/'direct/src/rt_reference.metal'
        path=a/(tag+'-msl')
        sp.run(['metal','-mmacosx-version-min=15.0','-fmodules-cache-path='+str(a/'modules'),
            '-fmetal-math-mode=safe','-DMODE='+str(mode),'-c',src,'-o',str(path)+'.air'],check=True)
        sp.run(['metal-opt','-S',str(path)+'.air','-o',str(path)+'.ll'],check=True)
        sp.run(['metallib',str(path)+'.air','-o',str(path)+'.metallib'],check=True)
        write(str(a/tag),str(a/(tag+'-cleanup')),'instcombine,simplifycfg,gvn,dce')
def run():
    for tag in names:
        folder=r.parent/(tag+'-four');folder.mkdir()
        with (folder/'runs.csv').open('w') as out,(folder/'run.log').open('w') as log:
            sp.run([a/'host',a,folder,*libs(tag)],stdout=out,stderr=log,check=True)
        with (folder/'extract.log').open('w') as out:
            sp.run([root/'agx/scripts/extract',*[a/(v+'.metallib.archive') for v in libs(tag)]],stdout=out,stderr=out,check=True)
def check():
    for tag in names:
        audit(tag+'-four',[tag],[x[len(tag):] for x in libs(tag)])
        arch=[a/(v+'.metallib.archive.bin') for v in libs(tag)]
        assert sha(arch[0])==sha(arch[1]) and all(p.stat().st_size for p in arch)
        print(tag,[Path(str(a/v)+'.metallib.archive.bin').stat().st_size for v in libs(tag)])
if __name__=='__main__':
    for x in sys.argv[1:]:
        {'build':build,'run':run,'check':check}[x]()
