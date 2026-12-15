"""Use existing 32-thread strict Metal devices and calibrated stage-counter harnesses."""
from coeff_compile import *
import typed_device as td
td.save=results
def family(stage):
    return [stage]+[basename(stage,q) for q in ['copy','middle','peel','pred']+(['hoist'] if stage=='msc' else [])]
def device(mode,tag,key,n,libs,reps=1,timer=False,altdict=None,exe=None):
    p=results/tag;paths=pool() if altdict is None else altdict
    if mode=='gpu' and not p.exists():
        with redirect_stdout(io.StringIO()):
            rows=td.run7(tag,key,n,libs,reps,timer,both,paths,exe=exe,strict=False)
    else:
        with redirect_stdout(io.StringIO()):rows=td.check7(tag,strict=False)
    j=json.loads((p/'run.json').read_text())
    assert j['proof']==both(key,n) and j['key']==key and j['libs']==libs
    assert j['n']==n and j['timer']==timer and j['reps']==reps and j['cpu']==j['proof'][0]
    for row,lib in zip(rows,libs):
        assert row[1]==lib and sha(p/(lib+'.metallib'))==sha(paths[lib])
        print(tag,lib,row[5],row[8],row[11],row[12][:10],row[13],round(row[16],3) if timer else '-',flush=True)
    for row in rows:
        assert row[5]==0 and row[13]==0
        if row[1].endswith('-wrong'):assert key=='eight' and row[8]>0
        else:assert row[8]==0,(tag,row[:11])
    return rows
def pilot(mode,key):
    keys=list(pool())
    if key!='eight':keys=[k for k in keys if not k.endswith('-wrong')]
    return device(mode,'pilot-'+key,key,1,keys)
if __name__=='__main__':
    for key in sys.argv[2:]:pilot(sys.argv[1],key)
