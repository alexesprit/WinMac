"""Run after demand_build.py. Use two private test encoders. No live compiler edits."""
from demand_build import *
def build():
    for variant,where in [('signed',full/'compiler'),('demand',tree)]:
        p=where/relative/'f16_host_tests.rs'
        src=p.read_text()
        begin='// composition probe starts'
        if begin in src:src=src[:src.index(begin)]+src[src.index('// composition probe ends')+len('// composition probe ends\n'):]
        k=src.index('    fn probe(body:')
        p.write_text(src[:k]+begin+'\n'+(root/'msc/src/composition.rs').read_text()+'// composition probe ends\n'+src[k:])
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','compose_probes','--','--nocapture'],
               cwd=where,env=dict(os.environ,COMPOSE_VARIANT=variant,COMPOSE_OUT=str(full),STUDY_DEMAND='1'),check=True)
def convert():
    args=[]
    for f in sorted(full.glob('probe_*.gfx')):
        args.extend(f.stem+e for e in ('','.signed','.demand'))
    assert len(args)==24
    sp.run([sys.executable,root/'msc/scripts/convert.py','--synthetic',*args],check=True)
if __name__=='__main__':(build if sys.argv[1]=='build' else convert)()
