"""Verify the tile formula away from the calibration grid and across segmented K."""
from fma_attribution import *
matrices=work/'holdout'
logs=raw/'fma-holdout'
for p in [matrices,logs]:p.mkdir(exist_ok=True)
checks=[('held','odd'),('add36','odd'),('mul17','even'),('only63','ties'),('all','ties')]
tests=[4,37,126,129,131]
def setup():
    model=plistlib.loads((replay/'wide-80-264-72.wmf2').read_bytes())
    m,k,n=80,264,72
    assert struct.unpack_from('<8I',model['constants'])==(7,9,13,0,m,k,n,0)
    for mode in ('odd','even','ties'):
        for pair in tests:
            frame=model.copy()
            left,right,initial=[bytearray(frame[k]) for k in ['left','right','initial']]
            for buf,offset,length in [(left,72,m*k),(right,104,k*n),(initial,56,m*n)]:
                buf[offset*2:(offset+length)*2]=bytes(length*2)
            expected=initial.copy()
            v=plistlib.loads((trial/f'layout-{mode}-0.wmf2').read_bytes())
            lx,ly=struct.unpack_from('<2e',v['left'],144)
            rx=struct.unpack_from('<e',v['right'],208)[0]
            ry=struct.unpack_from('<e',v['right'],208+128)[0]
            for row in range(m):
                half(left,72+row*k+2*pair,lx);half(left,72+row*k+2*pair+1,ly)
                for col in range(n):half(expected,56+row*n+col,value(mode))
            for col in range(n):
                half(right,104+2*pair*n+col,rx);half(right,104+(2*pair+1)*n+col,ry)
            frame.update(left=bytes(left),right=bytes(right),initial=bytes(initial),expected=bytes(expected))
            (matrices/f'layout-{mode}-{pair}.wmf2').write_bytes(plistlib.dumps(frame,fmt=plistlib.FMT_BINARY))
    runner=(trial/'run.py').read_text().replace(str(dest),str(logs)).replace(str(trial),str(matrices))
    (matrices/'run.py').write_text(runner)
def run_holdout():
    for tag,mode in checks:
        if (logs/tag).exists():
            assert all((logs/tag/f'layout-{mode}-{i}/report.json').is_file() for i in tests)
            continue
        for key in ['same',tag]:shutil.copyfile(work/(key+'.metallib'),matrices/(key+'.metallib'))
        with (logs/(tag+'.log')).open('w') as log:
            sp.run([sys.executable,matrices/'run.py',tag,'same',tag,'4',*[f'layout-{mode}-{i}' for i in tests]],
                env=dict(os.environ,STUDY_DIRECT=str(root/'direct/artifacts/gemm.metallib')),check=True,stdout=log,stderr=log)
        for key in ['same',tag]:
            ar=matrices/(key+'.metallib.archive')
            sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
            assert Path(str(ar)+'.bin').read_bytes()==(trial/(ar.name+'.bin')).read_bytes()
if __name__=='__main__':
    if 'build' in sys.argv:setup()
    if 'run' in sys.argv:run_holdout()
    if 'check' in sys.argv:validate(logs,matrices,checks,tests,raw/'fma-held-replay.csv')
