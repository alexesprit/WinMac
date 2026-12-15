"""Independent third start, without replacing the original predicted or measured files."""
from word_forecast import *
from types import FunctionType
from contextlib import redirect_stdout
import io
def repeat(mode):
    plan()
    libs=rp.pool(focus)
    names=['direct-stock','msc-guard','msc-stock','direct-guard']
    env=dict(vars(device),space=home,focus=focus,save=store,libraries={})
    for fname in ('check7','run7'):
        fn=env[fname];env[fname]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
    os.environ['SIBLING_ARCHIVES']=str(atlas/('libraries-'+focus))
    with (store/'third.csv').open('w',buffering=1) as f:
        out=csv.writer(f);out.writerow('label route stock guard saving prediction'.split())
        for key in ['mirror','chunk8','chunk4','chunk2','six','straddle','two','four']:
            ref=admission(focus,key,256)[0]
            t=f'third-{key}';d=store/t
            assert (store/f'series-9a6e-{key}-1-check'/'results.csv').exists()
            for i,p in libs.items():
                assert sha(p)==sha(atlas/('libraries-'+focus)/(i+'.metallib'))
            with redirect_stdout(io.StringIO()):
                if mode=='run' and not d.exists():
                    env['run7'](t,key,256,reps=11,timer=True,admission=lambda a,b:ref,libs=names,pool=libs,exe=atlas/'four-6')
                local=env['check7'](t,True)
            meta=json.loads((d/'run.json').read_text())
            assert meta['proof']==ref and meta['libs']==names and meta['args'][2]==str(home/(focus+'.slots'))
            assert len(local)==4
            med={}
            for row in local:
                name=row[1]
                assert row[13]==0 and row[14]==12 and row[15]>0
                assert row[12]==sha(rp.ss.native(libs[name]))
                assert sha(d/(name+'.metallib'))==sha(libs[name])
                med[name]=row[16]
            pred=next(q['wave_prediction'] for q in records(store/'predictions.csv') if q['case']==key)
            for r in ('msc','direct'):
                x,y=med[r+'-stock'],med[r+'-guard']
                out.writerow([key,r,x,y,x-y,pred])
                print(key,r,round(x-y,3),pred,flush=True)
if __name__=='__main__':repeat(sys.argv[1])

