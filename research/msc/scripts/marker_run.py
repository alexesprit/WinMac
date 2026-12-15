"""Run WinMac input-level markers through the extended PR58 fixtures."""
from markers import *
sys.path.insert(0,str(root/'agx/scripts'))
import fma_extend as basis
import fma_attribution as mapping
data=marker/'replay'
logs=results/'marker-trials'
for p in [data,logs]:p.mkdir(exist_ok=True)
cases={'same':'base','addall':'all','held':'held','add00':'s00','add31':'s31','add36':'s36','add63':'s63',
       **{'code'+str(i):'code'+str(i) for i in range(6)}}
def prepare_runner():
    for label,srcname in cases.items():
        shutil.copyfile(marker/(srcname+'.metallib'),data/(label+'.metallib'))
    template=(basis.matrices/'run.py').read_text()
    (data/'run.py').write_text(template.replace(str(basis.matrices),str(data)).replace(str(basis.logs),str(logs)))
    for f in basis.matrices.glob('layout-odd-*.wmf2'):shutil.copyfile(f,data/f.name)
def run_marker():
    for label in cases:
        if label=='same':continue
        if (logs/label).exists():
            assert all((logs/label/f'layout-odd-{k}/report.json').is_file() for k in basis.tests)
            continue
        with (logs/(label+'.log')).open('w') as log:
            sp.run([sys.executable,data/'run.py',label,'same',label,'4',*[f'layout-odd-{k}' for k in basis.tests]],
                check=True,env=dict(os.environ,STUDY_DIRECT=str(root/'direct/artifacts/gemm.metallib')),stdout=log,stderr=log)
        for key in ['same',label]:
            ar=data/(key+'.metallib.archive')
            sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
        print(label,flush=True)
def audit():
    mapping.work=data
    mapping.trial=data
    for key,n in cases.items():
        for ext in ['.metallib','.metallib.archive.bin']:
            assert (marker/(n+ext)).read_bytes()==(data/(key+ext)).read_bytes()
    mapping.validate(logs,data,[(label,'odd') for label in cases if label!='same'],basis.tests,results/'marker-replays.csv')
if __name__=='__main__':
    if 'build' in sys.argv:prepare_runner()
    if 'run' in sys.argv:run_marker()
    if 'check' in sys.argv:audit()
