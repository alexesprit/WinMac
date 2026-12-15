"""Lower only proven, explicitly sampled images on the taken lane path."""
import inner_dynamic
from inner import *
from inner_scan import work
out=tree/'guard'
def install_guard():
    install()
    p=tree/relative
    r=p.parent/'resource.rs'
    edit(r,'pub struct Waterfall {','pub struct Waterfall {\n    pub(crate) study_images: Vec<Site>,')
    edit(r,'                    out.waterfall.loads.push(image);','                    out.waterfall.loads.push(image);\n                    out.waterfall.study_images.push((block,access));')
    f=p/'lower.rs'
    mark='    fn image(&mut self, inst: &Inst, b: usize, i: usize) -> Result<(), Why> {\n'
    edit(f,mark,mark+(root/'msc/src/inner_guard.inc').read_text())
    edit(f,'let lowered = self.image_op(inst, b, i);','let lowered = self.image_op(inst, b, i, false);')
    edit(f,'fn image_op(&mut self, inst: &Inst, b: usize, i: usize)','fn image_op(&mut self, inst: &Inst, b: usize, i: usize, inside:bool)')
    s=f.read_text()
    start=s.index('fn image_op(')
    f.write_text(s[:start]+s[start:].replace('let guard = self.guard(b, i)?;','let guard = if inside {None} else {self.guard(b,i)?};',1))
    # Add the dynamic fixture without changing the registered layout of static tests.
    f=p/'waterfall_tests.rs'
    s=f.read_text().replace('            views,','            views,\n            range(ResourceType::Srv, 264, 4, 0, 0),')
    f.write_text(s+(root/'msc/src/inner_dynamic.rs').read_text())
def env():
    return dict(os.environ,STUDY_INNER='1',STUDY_REORDER='1',STUDY_GUARD='1',VARIANT='branch',INNER_OUT=str(fixtures))
def test_guard():
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--features','diagnostics','--lib','dynamic_images','--','--nocapture'],cwd=tree,env=env(),check=True)
    for c in inner_dynamic.labels:
        p=fixtures/('tex_'+c+'_branch')
        for ext in ('gfx','dxil'):
            assert (p.with_suffix('.'+ext).read_bytes()==(fixtures/f'tex_{c}_inner.{ext}').read_bytes())==(ext=='gfx')
def convert_guard():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[f'tex_{c}_branch' for c in inner_dynamic.labels]],check=True)
def emit():
    out.mkdir(exist_ok=True)
    with (raw/'inner-guard.csv').open('w',buffering=1) as log:
        w=csv.writer(log);w.writerow('hash selected guarded dxil_B'.split())
        for row in table:
            h=row['hash']
            dst=out/(h+'-branch.dxil')
            proc=sp.run([tree/'target/release/examples/vote_emit',data/(h+'.cdxil'),dst],env=env(),stderr=sp.PIPE,check=True,text=True)
            (out/(h+'.log')).write_text(proc.stderr)
            w.writerow([h,proc.stderr.count('inner accepted'),proc.stderr.count('inner guarded'),dst.stat().st_size])
if __name__=='__main__':
    for op in sys.argv[1:]:dict(install=install_guard,test=test_guard,convert=convert_guard,compile=compile,emit=emit)[op]()
