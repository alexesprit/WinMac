"""A separate invalid compute metadata control. Never submitted to MSC or a device."""
from loop_dxil import *
bad=d/'negative';tool=bad/'target/release/examples/vote_emit'
p=bad/'oversize.dxil';report=r/'oversize.csv'
lib=Path.home()/'WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libdxcompiler.dylib'
env=dict(os.environ,DXC_LIB=str(lib))
def run():
    if not bad.exists():shutil.copytree(tree,bad,ignore=shutil.ignore_patterns('target'))
    code=tree/src.relative/'shader.rs'
    before='let t = threads.map(|n| Some(i32c(&mut self, n)));'
    after='let t = [1024,4,1].map(|n| Some(i32c(&mut self, n)));'
    assert code.read_text().count(before)==1
    (bad/src.relative/'shader.rs').write_text(code.read_text().replace(before,after))
    with (r/'oversize-build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=bad,stdout=log,stderr=log,check=True)
        h=family[0]
        e=src.environment('off',p)
        del e['STUDY_MASK_MODE']
        e['STUDY_LOOP']=''
        sp.run([tool,src.data/(h+'.cdxil'),src.rows[h]['mode']],cwd=bad,env=e,stdout=log,stderr=log,check=True)
        sp.run([root/'msc/artifacts/dump',p],env=env,stdout=log,stderr=log,check=True)
    with report.open('w') as out,(r/'oversize.log').open('w') as log:
        sp.run([d/'check',d/(h+'-00.dxil'),p],env=env,stdout=out,stderr=log,check=True)
def check():
    records=list(csv.DictReader((r/'validator.csv').open()))
    assert len(records)==28 and {Path(q['path']).name for q in records}=={q.name for q in d.glob('*.dxil')}
    assert all(q['call']==q['status']=='00000000' and q['diagnostics']=='0' for q in records)
    listing=Path(str(p)+'.dis').read_text()
    assert '!{i32 1024, i32 4, i32 1}' in listing and body(listing)==body(dis(family[0]))
    good,test=list(csv.DictReader(report.open()))
    print(good['status'],test['status'],test['diagnostics'])
    assert good['status']=='00000000' and (test['status']!='00000000' or test['call']!='00000000')
if __name__=='__main__':
    if sys.argv[1]=='run':run()
    check()
