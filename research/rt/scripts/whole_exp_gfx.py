"""Synthetic four-word v_exp_f32 GFX10 probe. Extend the isolated resource-aware early selector."""
from whole_exp import *
d=a/'exp'
d.mkdir(exist_ok=True)
e=r/'exp'
e.mkdir(exist_ok=True)
def rust():
    # Reuse both the WinMac test assembler and the direct selector hooks in full.py.
    base=root/'direct/artifacts/full/compiler'
    tree=d/'compiler';rel='crates/winmac-shader/src/emit/f16_host_tests.rs'
    if not tree.exists():shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled'))
    body=(base/rel).read_text()
    lo=body.index('    let mut programs = cases().to_vec();',body.index('fn produce_offline_probes'))
    hi=body.index('    for (name, body) in programs',lo)
    (tree/rel).write_text(body[:lo]+'''    let body:Vec<_>=(1..=4).map(|i|vop1(0x25,i+4,v(i))).collect();
    let programs=[("exp",body)];
'''+body[hi:])
    backend=(root/'direct/src/air_backend.rs').read_text()
    line='                    "v_cvt_f32_u32" => {'
    assert backend.count(line)==1
    (tree/'crates/winmac-shader/air_backend.rs').write_text(backend.replace(line,'''                    "v_exp_f32" => {
                        put(&format!("{d}s"),format!("bitcast i32 {a} to float"));
                        put(&format!("{d}f"),format!("call float @air.fast_exp2.f32(float {d}s)"));
                        put(&d,format!("bitcast float {d}f to i32"));
                    }
'''+line))
    import os
    with (e/'rust.log').open('w') as out:
        sp.run(['cargo','test','--offline','--quiet','-p','winmac-shader','--lib','produce_offline_probes','--','--nocapture'],
               cwd=tree,stdout=out,stderr=out,env=dict(os.environ,FULL_PROBES=str(d)),check=True)
    assert (d/'exp.status').read_text()=='accepted'
    assert (d/'exp.direct.ll').read_text().count('@air.fast_exp2')==4
    print('exp GFX10',len((d/'exp.gfx').read_bytes()))
if __name__=='__main__' and 'rust' in sys.argv:rust()
def convert():
    src=(root/'msc/scripts/convert.py').read_text().replace('parents[2]','parents[4]')
    src=src.replace("folder=base/'replay/artifacts'","folder=base/'rt/artifacts/whole/exp'")
    (d/'convert.py').write_text(src)
    with (e/'convert.log').open('w') as out:
        sp.run([sys.executable,d/'convert.py','exp'],check=True,stdout=out,stderr=out)
if __name__=='__main__' and 'convert' in sys.argv:convert()
import os
paths=['exp','edited','direct','msl0','msl1','flags']
def air():
    from emit import library,llvm
    # Use the same ABI declaration as the full-program selector, without
    # running its file-generating batch loop on previous research inputs.
    meta={}
    source=(root/'direct/scripts/full_air.py').read_text()
    import ast
    for decl in ast.parse(source).body:
        if isinstance(decl,ast.Assign) and decl.targets[0].id in ('prefix','suffix'):
            meta[decl.targets[0].id]=ast.literal_eval(decl.value)
    code=meta['prefix']+(d/'exp.direct.ll').read_text()+meta['suffix'].replace('float @air.fma.f32(float, float, float)','float @air.fast_exp2.f32(float)')
    (d/'direct.ll').write_text(code)
    mod=llvm.parse_assembly(code);mod.verify()
    (d/'direct.metallib').write_bytes(library(mod.as_bitcode(),b'direct'))
    sys.path.insert(0,str(root/'air/scripts'))
    from passes import write
    text=(d/'exp-typed.original.ll').read_text()
    assert text.count('@air.fast_exp2.f32')==5
    alt=text.replace('@air.fast_exp2.f32','@air.exp2.f32')
    for key,s in [('flags',alt),('edited',alt.replace('call reassoc nsz arcp contract afn float @air.exp2','call float @air.exp2'))]:
        write(str(d/'exp'),str(d/key),'verify',s)
def prepare():
    for m in [0,1]:
        stem=d/('msl'+str(m))
        cmd=['metal','-fmodules-cache-path='+str(d/'modules'),'-std=metal3.2','-fno-fast-math',f'-DPRECISE={m}']
        sp.run(cmd+['-S','-emit-llvm',root/'rt/src/whole_exp.metal','-o',stem.with_suffix('.ll')],check=True)
        sp.run(cmd+['-c',root/'rt/src/whole_exp.metal','-o',stem.with_suffix('.air')],check=True)
        sp.run(['metallib',stem.with_suffix('.air'),'-o',stem.with_suffix('.metallib')],check=True)
    src=(root/'direct/artifacts/full/run.m').read_text()
    lo=src.index('    uint32_t *a=x.contents');hi=src.index('    unsigned slot=',lo)
    src=src[:lo]+'''    uint32_t *a=x.contents,*b=y.contents;
    NSData *input=[NSData dataWithContentsOfFile:@(getenv("STUDY_EXP"))];
    check(input.length==4*n,nil,"input");memcpy(a,input.bytes,n*4);
    BOOL differential=YES;const char *name="probe_exp";
'''+src[hi:]
    src=src.replace('        if(!t){','        if(!t){',1)
    src=src.replace('        for(int l=0;l<n;l++){','''        if(t){
            NSString *file=[@(getenv("DEST")) stringByAppendingPathComponent:[NSString stringWithFormat:@"%d.out",i]];
            NSData *first=[NSData dataWithContentsOfFile:file];
            check(first.length==n*4 && !memcmp(first.bytes,b,n*4),nil,"repeat");
        }
        for(int l=0;l<n;l++){''')
    assert 'nil,"repeat"' in src
    (d/'measure.m').write_text(src)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-I',root/'direct/src','-framework','Foundation','-framework','Metal',d/'measure.m','-o',d/'measure'],check=True)
    used=sorted({int(q['word']) for m in range(2,6) for q in read(a/('traced-'+str(m))/'args.csv')})
    assert len(used)==5496
    (d/'observed.bin').write_bytes(struct.pack('<%dI'%len(used),*used))
    with (d/'input.bin').open('wb') as f:
        for w in used:f.write(struct.pack('<4I',w,w,w,w))
        for i in range(4*len(used),1<<20):
            t=i%(1<<18)
            f.write(struct.pack('<f',-t*(2.**[-30,-36,-26,-17][i>>18])))
def device(label):
    out=e/label;out.mkdir()
    seq=paths if label.endswith('0') else paths[::-1]
    libs=[]
    for k in seq:
        lib=out/(k+'.metallib')
        shutil.copyfile(d/lib.name,lib);libs.append(lib)
    env=dict(os.environ,STUDY_EXP=str(d/'input.bin'),SLOT='1' if label.endswith('0') else '4',DEST=str(out))
    (out/'manifest.json').write_text(json.dumps(dict(order=seq,slot=env['SLOT'],input=sha(d/'input.bin'),runner=sha(d/'measure'))))
    with (out/'times.csv').open('w') as f,(out/'run.log').open('w') as l:
        z=sp.run([d/'measure',*libs],stdout=f,stderr=l,env=env,timeout=120)
    if z.returncode:print((out/'run.log').read_text()[-450:]);z.check_returncode()
    with (out/'extract.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*sorted(out.glob('*.archive'))],check=True,stdout=f)
    print(label,len(read(out/'times.csv')),flush=True)
if __name__=='__main__':
    if 'air' in sys.argv:air()
    if 'prepare' in sys.argv:prepare()
    if 'device' in sys.argv:
        for label in sys.argv[2:]:device(label)
