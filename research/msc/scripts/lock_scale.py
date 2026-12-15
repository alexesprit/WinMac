"""Use the same exact Wave64 branch semantics under independently indexed group load."""
from lock_exact import patch
from halves import *
def build(caps):
    patch()
    s=(root/'msc/src/lock.rs').read_text().split('fn test_votes')[0]
    s=s.replace('let n=native(words,true,threads,lds);','''let mut n=native(words,true,threads,lds);
    let StageIo::Cs(ref mut cs)=n.io else{unreachable!()};
    cs.rsrc2|=1<<7;''')
    p=emit/'halves_tests.rs'
    p.write_text(p.read_text().split(s.splitlines()[0])[0].rstrip()+'\n\n'+s+(root/'msc/src/lock_scale.rs').read_text())
    for cap in caps:
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::halves_tests::emit_scale_cases','--','--nocapture','--test-threads=1'],cwd=tree,env=dict(os.environ,HALF_OUT=str(fixtures),STUDY_VOTES=cap,STUDY_FORCE_LOCK='1'),check=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2:] or ['0','2','3'])
    else:convert('large_')
