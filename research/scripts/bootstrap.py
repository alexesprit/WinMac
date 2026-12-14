"""Make ignored directories and preserve the small, local-only prerequisites.
Never downloads inputs. Never replaces existing copies."""
from pathlib import Path
import hashlib,os,shutil,subprocess as sp
base=Path(__file__).resolve().parents[1]
tmp=Path('/tmp')
for folder in ['air','agx','direct','replay','msc','rt']:
    for sub in ['raw','artifacts']:(base/folder/sub).mkdir(exist_ok=True,parents=True)
def local(src,dest):
    p=base/dest
    if not p.exists():
        if not src.exists():
            print('unavailable',src)
            return
        p.parent.mkdir(exist_ok=True,parents=True)
        if src.is_dir():shutil.copytree(src,p,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc','.venv'))
        else:shutil.copyfile(src,p)
    if p.is_file():print(hashlib.sha256(p.read_bytes()).hexdigest(),dest)
    else:print('local tree',dest)
for f in ['uint-base.dxil','uint-base.dxil.metallib']:
    local(tmp/'winmac-apple10-experiments/probes'/f,'air/artifacts/'+f)
for f in ['A-hair.dxil','A-hair.metallib','A-nohair.dxil','A-nohair.metallib','center.wmf2','full.wmf2','scattered.wmf2','empty.wmf2']:
    local(tmp/'replay71-results'/f,'replay/artifacts/'+f)
scratch=Path.home()/'Library/Application Support/orca/chat-scratch'
local(scratch/'74f7536ccecd63710839a77a4b51f528/m5-agx','agx/artifacts/study')
for d in ['m5-agx-decoder','m5-study-applegpu','m5-study-mesa/src/asahi/isa','m5-study-profiler']:
    local(tmp/d,'agx/artifacts/tools/'+d)
for ref in ['781f76d','8d32b8d','174dd03','5ba47ffb']:
    print(ref,sp.check_output(['git','rev-parse','--verify',ref+'^{commit}'],text=True,cwd=base).strip())
