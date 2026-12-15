"""Instrument only a second disposable PR71 tool copy for guard tests."""
from pathlib import Path
import shutil,subprocess
base=Path(__file__).resolve().parents[1]
d=base/'artifacts'
target=d/'scope-tool'
shutil.copytree(d/'tool/tools',target/'tools',dirs_exist_ok=True)
src=target/'tools/metal/frame-replay'
f=src/'matmul-dxil.h'
f.write_text(f.read_text()+'\n'+(base/'src/disjoint.h').read_text())
f=src/'matmul-layout.h'
needle='            bindings[mode]=originalBindings(gpu,inputs,product,params);'
s=f.read_text();assert s.count(needle)==1
s=s.replace(needle,needle+'''
            if ([mode isEqual:@"candidate"]) {
                const char *inject=getenv("STUDY_REFUSE");
                BOOL ok=disjointReplay(bindings[mode], inject);
                fprintf(stderr,"binding check %s segments=%lu injection=%s\\n",ok?"narrow":"broad",(unsigned long)(params.length/32),inject?:"none");
                if (!ok) state=results[@"dxil"][@"state"];
                check(state && ok==(inject==NULL),@"Unexpected binding decision");
            }''')
f.write_text(s)
subprocess.run(['bash',target/'tools/macos/build-local.sh'],check=True)
s=(base/'scripts/run.py').read_text()
assert s.count("tool=a/'tool/")==1
(d/'run_scoped.py').write_text(s.replace("tool=a/'tool/","tool=a/'scope-tool/"))
