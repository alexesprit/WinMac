"""Compile a diagnostic alternate output in a second disposable WinMac tree."""
from prefix_paths import *
import prefix_build as pb
watch=dest/'watch';watch.mkdir(exist_ok=True)
scratch=base/'watch';scratch.mkdir(exist_ok=True)
private=base/'observer'
exe=private/'target/release/examples/vote_emit'
def injected():
    t=(root/'msc/src/study_prefix.rs').read_text()
    anchor='        if mode == "scan" {'
    code='''        if matches!(mode.as_str(),"watch"|"watchall") {
            self.observe_prefix(work,&plan,mode=="watchall");
            return;
        }
'''
    assert t.count(anchor)==1
    return t.replace(anchor,code+anchor)+'\ninclude!("prefix_watch.inc");\n'
def build(mode):
    mod=private/pb.relative/'bitcode/opt'
    if mode=='run':
        if not private.exists():
            shutil.copytree(pb.tree,private,ignore=shutil.ignore_patterns('target','*.dxil','*.ssa','*.cdxil'))
        (mod/'study_prefix.rs').write_text(injected())
        shutil.copyfile(root/'msc/src/prefix_watch.inc',mod/'prefix_watch.inc')
        with (watch/'build.log').open('w') as f:
            sp.run(['cargo','build','--offline','--release','-p','winmac-shader','--example','vote_emit'],cwd=private,stdout=f,stderr=f,check=True)
    assert (mod/'study_prefix.rs').read_text()==injected()
    assert sha(mod/'prefix_watch.inc')==sha(root/'msc/src/prefix_watch.inc')
    print(sha(exe))
if __name__=='__main__':build(sys.argv[1])
