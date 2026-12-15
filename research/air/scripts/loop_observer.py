"""Reuse the previous WinMac per-lane observer on the row-load values, in a new tree."""
from loop_admit import *
import prefix_watch as pw,prefix_wemit as pe
builddir=work/'observer'
binary=builddir/'target/release/examples/vote_emit'
obs=folder/'observer'
product=work/'observed'
for p in (obs,product):p.mkdir(exist_ok=True)
def edit():
    text=(root/'msc/src/prefix_watch.inc').read_text()
    a=text.index('        let mut pick =')
    b=text.index('        // Follow physical edges')
    c=text.index('                if let Some((tag, v))')
    d=text.index('                finish[b] =')
    return text[:a]+(root/'air/src/loop_events.inc').read_text()+text[b:c]+(root/'air/src/loop_fold.inc').read_text()+text[d:]
def build(task):
    mod=builddir/pw.pb.relative/'bitcode/opt'
    if task=='run':
        if not builddir.exists():
            shutil.copytree(pw.pb.tree,builddir,ignore=shutil.ignore_patterns('target','*.dxil','*.ssa','*.cdxil'))
        (mod/'study_prefix.rs').write_text(pw.injected())
        (mod/'prefix_watch.inc').write_text(edit())
        with (obs/'compiler.log').open('w') as f:
            subprocess.run(['cargo','build','--offline','--release','-p','winmac-shader','--example','vote_emit'],
                           cwd=builddir,stdout=f,stderr=f,check=True)
    assert (mod/'study_prefix.rs').read_text()==pw.injected()
    assert (mod/'prefix_watch.inc').read_text()==edit()
    print('observer',sha(binary))
if __name__=='__main__':build(sys.argv[1])
