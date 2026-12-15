"""End-to-end attribution of two input modifiers on each of five private controls.
No modified program reaches a command encoder.
"""
from lds_build import *
import csv,hashlib
stage=a/'signs';report=r/'signs';tool=stage/'compiler'
evidence=root/'agx/raw/elementary2'
for p in stage,report:p.mkdir(exist_ok=True)
def read(x):return list(csv.DictReader(x.open()))
marks=read(evidence/'fneg.csv')
keys=sorted(set(v['hash'] for v in marks))
inputs={h:data/(h+'.cdxil') for h in keys}
def reference(h):
    ref,=[v for v in read(evidence/'candidates.csv') if v['hash']==h]
    return a/ref['src'],ref
def pcs():
    dep=a/'markers/compiler/target/debug/deps'
    lib,=dep.glob('libwinmac_shader-*.rlib')
    sp.run(['rustc','--edition=2024','-L','dependency='+str(dep),'--extern','winmac_shader='+str(lib),
            root/'msc/src/sign_pcs.rs','-o',stage/'pcs'],check=True)
    with (report/'pcs.csv').open('w') as f:sp.run([stage/'pcs',*inputs.values()],stdout=f,check=True)
def which(h):
    seen=[q for q in read(report/'pcs.csv') if q['hash']==h and q['operation']=='v_exp_f32']
    assert all(x['wave64']=='true' and x['patched']=='false' and x['abs']=='0' for x in seen)
    sel=[int(t['pc']) for t in seen if t['encoding']=='Vop3' and t['neg']=='1' and t['bytes']=='8']
    assert len(sel)==2
    return sel
def build():
    if not tool.exists():
        shutil.copytree(tree,tool,ignore=shutil.ignore_patterns('target','*.dxil','*.cdxil','*.ssa','synthetic'))
    folder=tool/relative
    shutil.copyfile(tree/relative/'mod.rs',folder/'mod.rs')
    shutil.copyfile(root/'msc/src/sign_tags.rs',folder/'sign_tags.rs')
    edit(folder/'mod.rs','fn prepare_for(container:', 'mod sign_tags;\nfn prepare_for(container:')
    edit(folder/'mod.rs','crate::range::build(&native.patched_code(), native.wave64, native.vgprs)?',
        'crate::range::build(&sign_tags::label(native.patched_code(),native.wave64), native.wave64, native.vgprs)?')
    with (report/'build.log').open('w') as log:
        sp.run(['cargo','build','--offline','-q','-p','winmac-shader','--example','vote_emit'],cwd=tool,stdout=log,stderr=log,check=True)
def label(h,mask):return f'{h}-sign{mask:02d}'
def compile_one(h,mask,mode):
    before=sha(inputs[h])
    key=label(h,mask)
    p=stage/(key+'.dxil');log=report/(key+'.log')
    env=dict(os.environ,STUDY_DEMAND='1',STUDY_VOTES='2',STUDY_READERS='disjoint',STUDY_SCOPE='off',STUDY_LDS='off',STUDY_SIGN_TAG=str(mask))
    if mode=='emit' and not p.exists():
        with log.open('w') as stream:
            sp.run([tool/'target/debug/examples/vote_emit',inputs[h],p],env=env,cwd=tool,stdout=stream,stderr=stream,check=True)
    lines=re.findall(r'^v-exp (\d+) (\d+) (\d+) (\d+)$',log.read_text(),re.M)
    expected={(pc,i,1^(mask>>i&1),mask>>(i+2)&1) for i,pc in enumerate(which(h))}
    assert lines and {tuple(map(int,l)) for l in lines}==expected
    assert before==sha(inputs[h])
    old=reference(h)[0].with_suffix('.dxil')
    same=sha(old)==sha(p)
    assert same==(not mask),(h,mask,same)
    return [h,mask,key,before,p.stat().st_size,sha(p)]
def generate(mode,masks):
    rows=[]
    for mask in masks:
        for h in keys:rows.append(compile_one(h,mask,mode))
    path=report/'emit.csv'
    if mode=='emit':
        with path.open('w') as f:
            w=csv.writer(f);w.writerow('hash mask name source size dxil'.split());w.writerows(rows)
    else:assert [list(map(str,q)) for q in rows]==[list(v.values()) for v in read(path)]
    print('emitted',len(rows),'masks',list(masks))
def msc():
    cmd=stage/'convert.py'
    body=(root/'msc/scripts/convert.py').read_text().replace('base=Path(__file__).resolve().parents[2]','base=Path(__file__).resolve().parents[3]')
    cmd.write_text(body.replace("work=base/'msc/artifacts'","work=base/'msc/artifacts/signs'").replace("folder=base/'replay/artifacts'",'folder=work'))
    todo=[z['name'] for z in read(report/'emit.csv') if not (stage/(z['name']+'-typed.original.ll')).exists()]
    for j in range(0,len(todo),25):sp.run([sys.executable,cmd,*todo[j:j+25]],check=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ('pcs','build','msc'):globals()[arg]()
        elif arg in ('emit','verify'):generate(arg,range(16))
        else:raise SystemExit(arg)

