"""Count surviving nearest-even casts and scratch interference on a recorded compute set.
Runs isolated translators, no GPU dispatch. Keeps per-input status for resumability."""
from vote import here,install
import os,shutil,subprocess as sp,csv,re,sys
from pathlib import Path
src=here/'artifacts/compiler'
dst=here/'artifacts/census'
data=Path.home()/'WinMac/reports/compiler-next'
output=here/'raw/coverage.csv'
if not dst.exists() or '--build' in sys.argv:
    assert 'let signed_nan' in (src/'crates/winmac-shader/src/emit/lower.rs').read_text()
    shutil.copytree(src,dst,ignore=shutil.ignore_patterns('target'),dirs_exist_ok=True)
    install(dst,True)
exe=dst/'target/debug/examples/vote_emit'
assert exe.exists()
items={v['hash']:float(v['touch']) for v in csv.DictReader((data/'work.csv').open()) if v['stage']=='Cs' and float(v['touch'])>0}
assert len(items)==744
for r in csv.DictReader((here.parent/'rt/artifacts/hot.csv').open()):
    items.setdefault(r['hash'],0.0)
items['f8425d3c03df62a0']=items.get('f8425d3c03df62a0',0.)
seen={v['hash'] for v in csv.DictReader(output.open())} if output.exists() else set()
with output.open('a') as f,(here/'raw/coverage-errors.log').open('a') as diag:
    w=csv.writer(f)
    if not f.tell():w.writerow('hash touch status f16 votes edges removed barriers output_bytes'.split())
    target=dst/'last.dxil'
    for n,h in enumerate(items):
        if h in seen:continue
        if n%100==0:print(n,len(items),flush=True)
        p=data/'containers'/(h+'.cdxil')
        if not p.exists():w.writerow([h,items[h],'missing']);continue
        try:
            proc=sp.run([exe,p,target],cwd=dst,env=dict(os.environ,STUDY_VOTES='2'),capture_output=True,text=True,timeout=25)
        except sp.TimeoutExpired:
            w.writerow([h,items[h],'timeout']);f.flush();continue
        stats=re.findall(r'written f16=(\d+) barriers=(\d+)',proc.stderr)
        tags=re.findall(r'votes=(\d+) waves=(\d+) slots=(\d+) edges=(\d+) removed=(\d+)',proc.stderr)
        if proc.returncode or not stats or len(stats)>1:
            status='error' if proc.returncode else 'multiple' if stats else 'no-stats'
            w.writerow([h,items[h],status]);diag.write(h+' '+proc.stderr[-800:]+'\n');diag.flush()
        else:
            f16,bar=stats[-1]
            v,waves,slots,edges,saved=tags[-1] if tags else (0,0,0,0,0)
            w.writerow([h,items[h],'ok',f16,v,edges,saved,bar,target.stat().st_size])
        f.flush()
