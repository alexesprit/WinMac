"""Transport controlled fields into the synthetic GFX10 probe's six PSOs.
Only execute an edit that reconstructs a whole donor from the offline compiler.
"""
from elementary_cross import *
from elementary_view import emit
work=d/'paths'
work.mkdir(exist_ok=True)
inputs=base.parent/'rt/artifacts/whole/exp'
panel=base.parent/'rt/raw/whole/exp/e0'
variants=['exp','edited','direct','flags','msl0','msl1']
targets=compact+['mix1','mix2','mix4','mix8','four0','four23']
def source(kind,ops4):
    if kind=='msl':
        raw=(base.parent/'rt/src/whole_exp.metal').read_text()
        rhs=','.join(ops[o].replace('$',f'x[{i}]') for i,o in enumerate(ops4))
        return raw.replace('fast::exp2(x)','float4('+rhs+')')
    raw=(inputs/'direct.ll').read_text()
    declare='declare float @air.fast_exp2.f32(float) nounwind readnone'
    raw=raw.replace(declare,'\n'.join(declare.replace('exp2',s) for s in ['exp2','log2','rsqrt']))
    for j,o in enumerate(ops4):
        v=f'%v{32+j}s'
        before=f'call float @air.fast_exp2.f32(float {v})'
        assert raw.count(before)==1
        if o=='recip':after=f'fdiv reassoc nsz arcp contract afn float 1.000000e+00, {v}'
        else:after=before.replace('exp2',{'log':'log2','exp':'exp2','rsqrt':'rsqrt'}[o])
        raw=raw.replace(before,after)
    return raw
def path(k):return panel/(k+'.metallib')
def main(k):return Path(str(path(k))+'.archive.bin').read_bytes()
def prediction(k,ops4):
    raw=main(k);group,=groups(raw)
    assert all(x.function=='exp' for x in group)
    i=group[0].pc
    return raw[:i]+b''.join(emit(o,j,'vector') for j,o in enumerate(ops4))+raw[i+40:]
def host():
    src=(inputs/'measure.m').read_text()
    i=src.index('        id<MTLBinaryArchive> ar=');j=src.index('        MTLBinaryArchiveDescriptor *ad=',i)
    src=src[:i]+'''        NSURL *url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
'''+src[j:]
    assert 'MTLPipelineOptionFailOnBinaryArchiveMiss' in src
    src=src.replace('n=1<<20','n=1024').replace('t<14','t<2').replace('r<16','r<1').replace('*1e6/16','*1e6')
    (work/'run.m').write_text(src)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-I',base.parent/'direct/src','-framework','Foundation','-framework','Metal',work/'run.m','-o',work/'run'],check=True)
def donors():
    db=catalog();host()
    offline=driver(work/'offline')
    with (r/'donors.csv').open('w',buffering=1) as output:
        offline.w=csv.writer(output)
        offline.w.writerow('name input predicted g17g g17s same_arch same_prediction'.split())
        for kind in ['direct','msl']:
            for t in targets:
                name=kind+'-'+t
                f=work/name
                src=f.with_suffix('.ll' if kind=='direct' else '.metal')
                src.write_text(source(kind,db[t][3]))
                cmd=['metal-as'] if kind=='direct' else ['metal','-fmodules-cache-path='+str(inputs/'modules'),'-std=metal3.2','-fno-fast-math','-DPRECISE=0','-c']
                sp.run(cmd+[src,'-o',f.with_suffix('.air')],check=True)
                library=f.with_suffix('.metallib')
                sp.run(['metallib',f.with_suffix('.air'),'-o',library],check=True)
                offline.compile_one(name,library,'direct' if kind=='direct' else 'reference',prediction(kind if kind=='direct' else 'msl0',db[t][3]))
    for row in csv.DictReader((r/'donors.csv').open()):
        if row['same_prediction']!='True':print(row['name'],'mismatch')
def execute(launch):
    db=catalog()
    summary=[]
    for t in targets:
        seed=targets.index(t)%2
        source=struct.pack('<128f',*data(seed)[:128])*8
        ref=(d/f'{t}.{seed}.out').read_bytes()
        expected=b''.join(ref[i:i+16] for i in range(0,len(ref),32))*4
        assert len(expected)==len(source)==4096
        for k in variants:
            key=k+'-'+t
            folder=work/key
            parent='msl' if k.startswith('msl') else 'direct'
            target=(work/'offline'/(parent+'-'+t+'-g17s.bin')).read_bytes()
            mother=main(k)
            change=prediction(k,db[t][3])
            if change!=target:
                print(key,'skipped, no complete donor');continue
            assert (mother==change)==(t=='exp')
            f=folder/'source.metallib';arc=folder/'source.metallib.archive'
            old=Path(str(path(k))+'.archive').read_bytes()
            assert old.count(mother)==1
            archive=old.replace(mother,change)
            if launch and not (folder/'ok.log').is_file():
                folder.mkdir(exist_ok=True)
                f.write_bytes(path(k).read_bytes())
                arc.write_bytes(archive)
                (folder/'input').write_bytes(source)
                env=dict(os.environ,DEST=str(folder),STUDY_EXP=str(folder/'input'),SLOT=str([1,4][seed]))
                res=sp.run([work/'run',f],env=env,stdout=sp.PIPE,stderr=sp.STDOUT)
                (folder/'trial.log').write_bytes(res.stdout);res.check_returncode()
                (folder/'ok.log').write_bytes(res.stdout)
            assert f.read_bytes()==path(k).read_bytes() and arc.read_bytes()==archive
            assert (folder/'input').read_bytes()==source and (folder/'ok.log').is_file()
            assert (folder/'1.out').read_bytes()==expected
            orig=(d/f'exp.{seed}.out').read_bytes()
            n=sum(ref[j:j+4]!=orig[j:j+4] for j in range(0,len(ref),4))*4
            assert (n==0)==(t=='exp')
            summary.append([k,t,seed,len(mother),' '.join(str(x) for x,y,z in changes(mother,change)),n,digest(archive),digest(expected)])
    print(len(summary),'runs with repeat checks',Counter(row[0] for row in summary))
    with (r/'paths.csv').open('w') as out:
        w=csv.writer(out);w.writerow('path donor seed size delta changed archive output'.split());w.writerows(summary)
if __name__=='__main__':
    if 'build' in sys.argv:donors()
    if 'run' in sys.argv or 'audit' in sys.argv:execute('run' in sys.argv)
