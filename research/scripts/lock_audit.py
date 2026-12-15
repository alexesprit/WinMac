"""Check original halves fixtures, exact-path controls and Wave64 timing series."""
from pathlib import Path
import sys,csv,hashlib,json,collections
R=Path(__file__).resolve().parents[1]
A=R/'msc/artifacts'
D=A/'waves'
F=A/'halves/fixtures'
M=R/'msc/raw'
def rows(p):return list(csv.DictReader(p.read_text().splitlines()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def halves():
    cases=rows(M/'halves.csv');assert len(cases)==63
    zeros=rows(M/'halves-zero.csv');assert len(zeros)==1
    assert sum(int(c['threads'])*int(c['per_lane']) for c in cases)==8758
    for row in cases+zeros:
        n=row['id']
        suffix='.zero' if row in zeros else ''
        p=D/(n+suffix+'.out')
        assert sha(p)==row['hash'] and int(row['guards'])==0 and row['repeat']=='True'
        t,k=int(row['threads']),int(row['per_lane'])
        got=memoryview(p.read_bytes()).cast('I')
        ref=memoryview((F/(n+'.expected')).read_bytes()).cast('I')
        assert len(ref)==t*k and len(got)==8*(t+1)
        assert (D/(n+suffix+'.bin')).stat().st_size==int(row['main_B'])
        errors=0
        for i,x in enumerate(got):
            if i>=t*8 or i%8>=k:assert x==0xcccccccc
            elif x!=ref[i//8*k+i%8]:
                assert not suffix and n=='halves_062' and i%8==7 and x==0xcccccccc and ref[i]==0
                errors+=1
        assert errors==int(row['errors'])==(64 if not suffix and n=='halves_062' else 0)
def small():
    for file,unique in [('lock',12),('lock-exact',16)]:
        records=rows(M/(file+'.csv'))
        assert len(records)==280 and len(set(x['reused'] for x in records))==unique
        failures=collections.Counter()
        for row in records:
            n,r=row['id'],row['reused']
            p=M/'lock'/(r+'-'+row['pattern']+'.out')
            assert sha(p)==row['hash'] and sha(D/(n+'.metallib'))==sha(D/(r+'.metallib'))
            assert sha(F/(n+'.gfx'))==sha(F/(n.replace('exact_','lock_')+'.gfx'))
            got=memoryview(p.read_bytes()).cast('I')
            t=int(row['threads'])
            assert len(got)==8*(1+t) and int(row['guards'])==0
            assert all(x==0xcccccccc for i,x in enumerate(got) if i>=8*t or i%8)
            errors=sum(x!=int(row['full_model']) for x in got[:-8:8])
            assert errors==int(row['errors'])
            if row['mode']=='form=lockstep':
                assert not errors
                if row['shape']=='single':assert int(row['barriers'])==2
            else:
                assert file=='lock' and row['shape'] in ['chain','single','pair','odd']
                assert not int(row['independent_errors'])
                failures[r]+=errors
        assert not failures if file=='lock-exact' else len(failures)==4 and set(failures.values())=={2044}
def oracle(shape,inputs,sites):
    members=set(inputs)
    h=0
    def step(v):return (33*h+k+v+1)&0xffffffff
    if shape=='exec':
        for lane,x in enumerate(inputs):
            h=0
            for k,j in sorted((x^((13*j+9)%64),j) for j in range(sites)):
                if k<64:h=step(j)
            yield h^lane
        return
    for k in range(64):
        for j in range(sites):
            hit=(k^((13*j+9)%64)) in members
            if shape=='diamond':
                if hit:
                    h=step(j)
                    if k^((13*(j+7)+9)%64) not in members:h=step(j+7)
            elif hit!=bool(j%2):h=step(j)
        if shape=='force' and k in members:h=(h+32)&0xffffffff
    for lane in range(64):yield h^lane
def scale():
    sys.path.insert(0,str(R/'msc/scripts'))
    from lock_ratios import ratios
    labels=['lock-scale','lock-back','lock-positions','lock-traffic']
    expected=list(ratios(labels))
    actual=(M/'lock-ratios.csv').read_text().splitlines()[1:]
    assert [','.join(map(str,r)) for r in expected]==actual and len(expected)==96
    known={}
    tested=0
    for label in labels:
        for p in (M/label).glob('*/samples.csv'):
            case=p.parent;name=case.name
            items=json.loads((case/'libraries.json').read_text())
            samples=rows(p)
            assert len(samples)==len(items)*18
            ref=(case/'expected.bin').read_bytes()
            assert len(ref)==2048*64*4
            key=sha(case/'input.bin'),sha(case/'expected.bin')
            if name not in known:
                known[name]=key
                sites=int((F/f'large_{name}_v0.label').read_text().split()[1])
                a=memoryview((case/'input.bin').read_bytes()).cast('I')
                answer=memoryview(ref).cast('I')
                # Independent scalar model including ordered operations and lane tagging.
                for i in range(0,len(a),64):
                    assert list(oracle(name,a[i:i+64],sites))==list(answer[i:i+64]),(name,i)
            assert known[name]==key
            for i,(filename,digest) in enumerate(items.items()):
                assert sha(D/filename)==digest and (D/(filename+'.archive.bin')).stat().st_size>0
                assert Path(samples[i]['path']).name==filename
                assert (case/f'{i+1}.out').read_bytes()==ref+bytes([165])*256
                assert sorted(int(x['trial']) for x in samples if Path(x['path']).name==filename)==list(range(18))
            assert all(not int(x['errors']) and float(x['us'])>0 for x in samples)
            tested+=len(samples)
    assert tested==1728 and len(known)==8
def check():
    halves();small();scale()
    assert len(rows(M/'vcc-reach.csv'))==14245
    assert sha(A/'amd-rdna2.xml')=='d671ecbc36543674ab59e9b2feffd56718fd2137e7ad913c314f2e2508b9f4f7'
    print('Wave64 controls passed including 63 upstream cases, expected lane-local discrepancies and 1728 scaled dispatches')
if __name__=='__main__':check()
