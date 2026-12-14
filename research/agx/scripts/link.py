"""Compare the official translator's saved stages with the runtime archive."""
from corpus import *
import csv
work=a/'link'; work.mkdir(exist_ok=True)
nt=Path(sp.check_output(['xcrun','-f','metal-as'],text=True).strip()).with_name('metal-nt')
def hs(b):return hashlib.sha256(b).hexdigest()
def diff(x,y):
    if len(x)!=len(y):return 'length'
    ix=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
    return f'{len(ix)}@{min(ix)}..{max(ix)}' if ix else 'equal'
def reloc(o):
    t=sp.check_output(['xcrun','otool','-rv',o.with_suffix('.obj')],text=True)
    o.with_suffix('.reloc').write_text(t)
    return [l for l in t.splitlines() if '_agc.' in l]
w=csv.writer(sys.stdout)
w.writerow('case configuration bytes runtime_diff offline_diff translate_vs_packaged sampler_relocs unchanged_relocs sha256'.split())
for lib in [next((base.parent/'rt/artifacts').glob('9a6e????????????.metallib')),base.parent/'replay/artifacts/A-hair.metallib']:
    n=lib.stem
    archive=Path(str(lib)+'.archive')
    runtime=Path(str(archive)+'.bin').read_bytes()
    offline=(a/'cross'/(n+'-g17s.bin')).read_bytes()
    b=archive.read_bytes()
    slices=[struct.unpack_from('>5I',b,8+20*i) for i in range(struct.unpack_from('>I',b,4)[0])]
    (_,_,p,size,_),=[s for s in slices if s[1]==11]
    embed=work/(n+'-embedded.metallib')
    embed.write_bytes(b[p:p+size])
    assert lib.read_bytes() in b and embed.read_bytes()[:4]==b'MTLB'
    pipeline=a/'cross'/(n+'.mtlp-json')
    for cfg,source,target,sdk in [('single',lib,'26.6','27.0'),('air-slice',embed,'26.6','27.0'),
                                  ('sdk',lib,'26.6','27.2'),('minimum',lib,'15.0','27.2')]:
        if cfg=='minimum' and '--include-unsupported' not in sys.argv:continue
        d=work/(n+'-'+cfg);d.mkdir(exist_ok=True)
        dst=d/'final.gpu'
        if not dst.exists():
            with (d/'compiler.log').open('w') as log:
                status=sp.run([nt,'-platform_version','macos',target,sdk,'-arch','applegpu_g17s','-save-temps','-j','1',
                               '-N',pipeline,source,'-o',dst],cwd=d,stdout=log,stderr=log)
            if status.returncode:
                w.writerow([n,cfg,'error',status.returncode]);sys.stdout.flush();continue
        t,=[x for x in d.glob('translate-*') if not x.suffix]
        before,after=extract(t),extract(dst)
        r1,r2=reloc(t),reloc(dst)
        w.writerow([n,cfg,len(after),diff(runtime,after),diff(offline,after),diff(before,after),len(r2),r1==r2,hs(after)])
        sys.stdout.flush()
