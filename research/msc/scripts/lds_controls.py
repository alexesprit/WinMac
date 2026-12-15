from lds_build import *
import csv,random,struct
d=a/'lds-controls'
def build():
    d.mkdir(exist_ok=True)
    e=tree/relative
    m=e/'mod.rs'
    if 'mod study_lds_cases;' not in m.read_text():
        with m.open('a') as f:f.write('\n#[cfg(test)]\nmod study_lds_cases;\n')
    orig=(e/'halves_tests.rs').read_text()
    lock=(root/'msc/src/lock.rs').read_text()
    (e/'study_lds_cases.rs').write_text(orig[orig.index('use crate::native'):orig.index('/// Per thread')]+
         orig[orig.index('fn native('):orig.index('fn lowered(')]+lock[:lock.index('fn test_votes(')]+
         (root/'msc/src/lds_controls.rs').read_text())
    for mode in ['off','fixed']:
        sp.run(['cargo','test','--offline','-p','winmac-shader','--lib','study_lds_cases::emit_lds_controls','--','--nocapture'],
              cwd=tree,env=dict(os.environ,LDS_DIR=str(d),STUDY_LDS=mode,STUDY_LDS_TRACE='1'),check=True)
    source=(a/'waves/lock.m').read_text()
    assert source.count('pipeline.computeFunction =')==1
    (d/'probe.m').write_text(source.replace('pipeline.computeFunction =','''pipeline.requiredThreadsPerThreadgroup = MTLSizeMake(threads,1,1);
        pipeline.maxTotalThreadsPerThreadgroup = threads;
        pipeline.computeFunction ='''))
    sp.run(['clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',d/'probe.m','-o',d/'probe'],check=True)
def convert():
    path=d/'convert.py'
    s=(work/'convert.py').read_text()
    path.write_text(s.replace("folder=base/'replay/artifacts/shapes'","folder=base/'msc/artifacts/lds-controls'"))
    sp.run([sys.executable,path,*[p.stem for p in sorted(d.glob('mixed-*.dxil'))]],check=True)
def inputs():
    edge=[0,4,252,256,504,508,512,516,0xfffffff8,0xfffffffc,0x80000000]
    yield 'edge',(edge*18)[:192]
    yield 'ramp',[v*4 for v in range(192)]
    yield 'reverse',[508-v*4 & 0xffffffff for v in range(192)]
    rng=random.Random(397)
    for i in range(7):
        yield 'rng'+str(i),[4*rng.randrange(160) if j%2 else rng.getrandbits(32)&~3 for j in range(192)]
def answer(t,addrs):
    def read(a):
        n=(a&0xffffffff)//4
        return n+1 if n<128 else 0
    return [read(a) for i in range(t) for a in (4*i,4*i+256,4*i+260,4*i+512,4*i-4,4*i,(i^32)*4,addrs[i])]
def test(device=False):
    records=[]
    for t in [64,128]:
        for mode in ['off','fixed']:
            stem=f'mixed-{t}-{mode}'
            dx=(d/(stem+'.dxil.dis')).read_text()
            guard=len(re.findall(r'icmp ult i32 %\d+, 128$',dx,re.M))
            lib=d/(stem+'.metallib')
            arc=d/(stem+'.archive')
            if device:
                for j,(key,addrs) in enumerate(inputs()):
                    q=sp.run([d/'probe',lib,'main',str(t),arc,'load' if j else 'write'],input=struct.pack('<192I',*addrs),
                        stdout=sp.PIPE,stderr=sp.PIPE)
                    (d/f'{stem}-{key}.log').write_bytes(q.stderr)
                    q.check_returncode()
                    (d/f'{stem}-{key}.bin').write_bytes(q.stdout)
                sp.run([root/'agx/scripts/extract',arc],check=True,stdout=sp.DEVNULL)
            main=Path(str(arc)+'.bin')
            for key,addrs in inputs():
                b=(d/f'{stem}-{key}.bin').read_bytes()
                assert len(b)==(t+1)*32 and b[-32:]==b'\xcc'*32
                got=struct.unpack('<'+str(8*t)+'I',b[:-32])
                expected=answer(t,addrs)
                bad=[(i//8,i%8,x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y]
                if bad:print(stem,key,len(bad),bad[:4],flush=True)
                records.append([stem,t,key,guard,8*t,len(bad),main.stat().st_size,sha(main)])
            print(stem,guard,main.stat().st_size)
    with (r/'lds-mixed.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('name threads pattern remaining words mismatch bytes sha'.split());w.writerows(records)
    assert all(x[5]==0 for x in records)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ['build','convert']:globals()[arg]()
        elif arg in ['device','check']:test(arg=='device')
        else:raise ValueError(arg)
