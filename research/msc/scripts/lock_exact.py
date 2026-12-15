"""Positive control: ask for one_wave_exact even when the old path succeeds."""
from lock import *
import lock
def patch():
    target=emit/'lockstep.rs'
    if 'STUDY_FORCE_LOCK' not in target.read_text():
        vote.edit(target,'    if emit_form_with(input, strict_opts(false), None, None).is_ok() {','''    if threads <= 64 && std::env::var_os("STUDY_FORCE_LOCK").is_some() {
        return one_wave_exact(input,options,cs,threads);
    }
    if emit_form_with(input, strict_opts(false), None, None).is_ok() {''')
def build_exact():
    patch()
    s=(root/'msc/src/lock.rs').read_text().replace('lock_{name}_','exact_{name}_')
    p=emit/'halves_tests.rs'
    p.write_text(p.read_text().split(s.splitlines()[0])[0].rstrip()+'\n\n'+s)
    for cap in ['0','1','2','3']:
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::halves_tests::emit_lock_cases','--','--nocapture','--test-threads=1'],cwd=tree,env=dict(os.environ,HALF_OUT=str(fixtures),STUDY_VOTES=cap,STUDY_FORCE_LOCK='1'),check=True)
    for p in fixtures.glob('exact_*.dxil'):
        prev=p.with_name('lock_'+p.name[6:])
        assert p.with_suffix('.gfx').read_bytes()==prev.with_suffix('.gfx').read_bytes()
        assert ('form=lockstep' in prev.with_suffix('.label').read_text())==(p.read_bytes()==prev.read_bytes())
        assert 'form=lockstep' in p.with_suffix('.label').read_text()
if __name__=='__main__':
    if sys.argv[1]=='build':build_exact()
    elif sys.argv[1]=='convert':convert('exact_')
    else:
        import lock_run
        lock_run.run(sorted(fixtures.glob('exact_*.dxil')),'lock-exact')
