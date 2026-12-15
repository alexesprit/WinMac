"""Tag the 64 MatMul AIR FMA sites using addend signs and synthetic basis matrices.
Each tag changes arithmetic intentionally. The runner's overall match should fail.
"""
from fma_map import *
import fma_sign as sign
import json,os,struct,plistlib,shutil,tempfile
dest=raw/'fma-trials'
trial=work/'trial'
for d in [dest,trial]:d.mkdir(exist_ok=True)
replay=root/'replay/artifacts'
def groups(full=False):
    for j in range(6):yield f'code{j}','add',[i for i in range(64) if i&(1<<j)]
    yield 'held','add',[i for i in range(64) if ((i*1117+7)%257)%9 in (1,4,8)]
def half(data,k,x):struct.pack_into('<e',data,k*2,x)
def build():
    sign.plan=groups
    sign.make_sign()
    with tempfile.TemporaryDirectory(dir='/private/tmp') as temp:
        f=Path(temp)/'sample.wmf2'
        sp.run([replay/'tool/target/frame-replay','matmul-layout',f,'64','8','64'],check=True)
        model=plistlib.loads(f.read_bytes())
    for mode in ['odd','even','ties']:
        for pair in range(4):
            frame=model.copy()
            left,right,initial=[bytearray(frame[k]) for k in ['left','right','initial']]
            for buf,offset,n in [(left,72,512),(right,104,512),(initial,56,4096)]:
                buf[offset*2:(offset+n)*2]=bytes(n*2)
            expected=initial.copy()
            for i in range(64):
                if mode=='ties':
                    # 3072*(1+1/1024) - 2^-14 rounds to 3075 at f32, then 3076.
                    lx,rx,ly,ry=3072.,1+1/1024,-2.**-14,1.
                elif mode=='odd':lx,rx,ly,ry=0.,0.,1.,1.
                else:lx,rx,ly,ry=1.,1.,0.,0.
                half(left,72+i*8+2*pair,lx)
                half(left,72+i*8+2*pair+1,ly)
                half(right,104+2*pair*64+i,rx)
                half(right,104+(2*pair+1)*64+i,ry)
                for j in range(64):half(expected,56+i*64+j,3076. if mode=='ties' else 1.)
            frame.update(left=bytes(left),right=bytes(right),initial=bytes(initial),expected=bytes(expected))
            (trial/f'layout-{mode}-{pair}.wmf2').write_bytes(plistlib.dumps(frame,fmt=plistlib.FMT_BINARY))
    # Isolated copy with saved files under AGX only, still uses the upstream runner.
    text=(root/'replay/scripts/run.py').read_text()
    text=text.replace("root=Path(__file__).resolve().parents[1]",'root=Path('+repr(str(root/'replay'))+')')
    text=text.replace("dest=root/'raw'/label","dest=Path("+repr(str(dest))+")/label")
    text=text.replace("fixture=a/(","fixture=Path("+repr(str(trial))+")/(")
    text=text.replace("return a/(v+","return Path("+repr(str(trial))+")/(v+")
    (trial/'run.py').write_text(text)
def targets():
    yield 'addall','odd'
    for name,op,indices in groups():yield name,'odd'
    for i in [0,1,2,17,36,63]:
        yield f'add{i:02}','odd'
        yield f'mul{i:02}','even'
    yield 'mulall','even'
    for k in ['all','only00','only17','only63']:yield k,'ties'
def run(pilot=False):
    for label,mode in targets():
        if pilot and label!='addall':continue
        if (dest/label).exists():
            assert all((dest/label/f'layout-{mode}-{k}'/'report.json').exists() for k in range(4)),label
            continue
        for key in ['same',label]:
            p=work/(key+'.metallib')
            shutil.copyfile(p,trial/p.name)
        env=dict(os.environ,STUDY_DIRECT=str(root/'direct/artifacts/gemm.metallib'))
        with (dest/(label+'.log')).open('w') as log:
            sp.run([sys.executable,trial/'run.py',label,'same',label,'4',*[f'layout-{mode}-{k}' for k in range(4)]],
                check=True,env=env,stdout=log,stderr=log)
        for key in ['same',label]:
            ar=trial/(key+'.metallib.archive')
            sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
            body=Path(str(ar)+'.bin').read_bytes()
            if path(key).is_file():assert path(key).read_bytes()==body,key
        print(label,flush=True)
if __name__=='__main__':
    if 'build' in sys.argv:build()
    if 'run' in sys.argv:run('pilot' in sys.argv)
