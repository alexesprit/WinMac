"""Synthetic WinMac Wave64 mask tests, using the same heap and lockstep harness."""
from reuse_build import *
import hashlib,statistics,struct
d=root/'msc/artifacts/waves'
cases=['pair','one','prefix']
branch='--branch' in sys.argv
if branch:
    sys.argv.remove('--branch')
    cases=['branch']
    os.environ['REP_BRANCH']='1'
variants=['off','private','both']
def fixtures():
    where=tree/relative
    base_text=(where/'halves_tests.rs').read_text()
    section=base_text[base_text.index('use crate::native'):base_text.index('/// Per thread')]
    section+=base_text[base_text.index('fn native('):base_text.index('fn lowered(')]
    s=(root/'msc/src/lock.rs').read_text().split('fn test_votes')[0]
    s=s.replace('let n=native(words,true,threads,lds);','''let mut n=native(words,true,threads,lds);
    let StageIo::Cs(ref mut cs)=n.io else{unreachable!()};
    cs.rsrc2|=1<<7;''')
    (where/'reuse_tests.rs').write_text(section+s+(root/'msc/src/reuse_tests.rs').read_text())
    mod=where/'mod.rs'
    if 'mod reuse_tests;' not in mod.read_text():
        with mod.open('a') as out:out.write('\n#[cfg(test)] mod reuse_tests;\n')
    for mode in variants:
        env=dict(os.environ,HALF_OUT=str(d),STUDY_VOTES='2',STUDY_DEMAND='1',STUDY_REUSE=mode)
        with (r/f'reuse-test-{int(branch)}-{mode}.log').open('w') as log:
            task=sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::reuse_tests::emit_rep_cases','--','--nocapture','--test-threads=1'],cwd=tree,env=env,stdout=log,stderr=log)
        lines=(r/f'reuse-test-{int(branch)}-{mode}.log').read_text().splitlines()
        print('\n'.join(x for x in lines if x.startswith(('start ','repeat ','compiled ','refused ','test result'))),flush=True)
        if task.returncode:print('\n'.join(lines[-30:]));task.check_returncode()
def convert_tests():
    names=[f'rep_{name}_{v}' for name in cases for v in variants]
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*names],check=True)
def host():
    if not (d/'lockbench.m').exists():
        from lock_bench import build
        build()
    s=(d/'lockbench.m').read_text().replace('lock_oracle.h','reuse_oracle.h')
    (d/'reusebench.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal','-I',root/'msc/src',d/'reusebench.m','-o',d/'reusebench'],check=True)
def selected(name):
    files=[d/f'rep_{name}_{v}.metallib' for v in variants]
    return list({sha(f):f for f in files}.values())
def run():
    host()
    for name in cases:
        case=r/'reuse'/name;case.mkdir(parents=True)
        lib=selected(name)
        env=dict(os.environ,PROGRAM=name,SITES='0',DEST=str(case))
        (case/'manifest.txt').write_text(''.join(f.name+' '+sha(f)+'\n' for f in lib))
        with (case/'samples.csv').open('w') as out,(case/'run.log').open('w') as log:
            sp.run([d/'reusebench',*lib],env=env,stdout=out,stderr=log,check=True)
        with (case/'extract.log').open('w') as log:
            sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in lib]],stdout=log,stderr=log,check=True)
        rows=list(csv.DictReader((case/'samples.csv').open()))
        print(name,[(v['trial'],v['errors']) for v in rows[:len(lib)]])
def audit():
    for name in ['tail','multiple']:
        assert len({sha(d/f'rep_{name}_{v}.dxil') for v in variants})==1
    for name in cases:
        case=r/'reuse'/name
        lib=selected(name)
        assert (case/'manifest.txt').read_text()==''.join(f.name+' '+sha(f)+'\n' for f in lib)
        a=memoryview((case/'input.bin').read_bytes()).cast('I')
        target=memoryview((case/'expected.bin').read_bytes()).cast('I')
        assert len(a)==len(target)==2048*64
        # Independent form: the final write to each active lane is at its label
        # or, for iteration < label, the previous iteration capped at 63.
        count=0
        for start in range(0,len(a),64):
            group=a[start:start+64]
            if name=='branch':
                word=0
                for label in sorted(set(x for x in group if x<64)):
                    for part in (group[:32],group[32:]):
                        mask=sum(1<<i for i,x in enumerate(part) if x==label)
                        word=(33*word+mask)&0xffffffff
                    word=(word+group[40])&0xffffffff
                assert all(target[start+j]==word^j for j in range(64))
                count+=64
                continue
            for lane,v in enumerate(group):
                last=min(v-1,63) if name=='prefix' else v
                result=0
                if 0<=last<64:
                    if name=='prefix':hit=[i for i,x in enumerate(group) if x>last]
                    else:hit=[i for i,x in enumerate(group) if x==last]
                    first=hit[0]
                    result=len(hit)+(first<<8)+(0 if name=='one' else (first^53)<<16)
                    count+=1
                assert target[start+lane]==result^lane
        rows=list(csv.DictReader((case/'samples.csv').open()))
        assert len(rows)==18*len(lib)
        for i,f in enumerate(lib,1):
            data=[v for v in rows if v['path']==str(f)]
            assert [int(v['trial']) for v in data]==list(range(18))
            assert all(int(v['errors'])==0 and float(v['us'])>0 for v in data)
            assert (case/f'{i}.out').read_bytes()==target.tobytes()+b'\xa5'*256
            text=(d/(f.stem+'-typed.original.ll')).read_text()
            print(name,f.stem,count,len(target),text.count('call void @air.wg.barrier'),text.count('call i32 @air.simd_ballot'),Path(str(f)+'.archive.bin').stat().st_size,
                round(statistics.median(float(v['us']) for v in data[2:]),2))

if __name__=='__main__':
    for act in sys.argv[1:]:
        assert act in ('fixtures','convert_tests','run','audit')
        globals()[act]()
