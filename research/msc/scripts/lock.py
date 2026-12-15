"""Compile a corpus of bounded branch tests with real WinMac lockstep selection."""
from halves import *
def build(caps):
    p=emit/'halves_tests.rs'
    assert p.is_file(),'run halves.py build first'
    marker='// Injected into the disposable upstream halves_tests module.'
    p.write_text(p.read_text().split(marker)[0].rstrip()+'\n\n'+(root/'msc/src/lock.rs').read_text())
    for cap in caps:
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::halves_tests::emit_lock_cases','--','--nocapture','--test-threads=1'],cwd=tree,env=dict(os.environ,HALF_OUT=str(fixtures),STUDY_VOTES=cap),check=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2:] or ['0','1','2','3'])
    else:convert('lock_')
