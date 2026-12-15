"""Retain the explicit-sync writer and make only the SCCP substitution conditional."""
from writer_build import *
import shutil
def build_probe():
    change=sources('explicit')
    name='attr-probe';d=out/name
    d.mkdir(exist_ok=True)
    for rel,body in change.items():
        p=out/'explicit'/Path(rel).name
        assert p.read_text()==body
        for item in (p,p.with_suffix('.cpp.o')):
            target=d/item.name
            if not target.exists():shutil.copy2(item,target)
            assert sha(item)==sha(target)
    key='AIRPrepare.cpp'
    change[key]='#include <cstdlib>\n'+edit((root/key).read_text(),
        '  Changed |= foldConditionalConstants(M);',
        '  if (!std::getenv("STUDY_NO_SCCP"))\n    Changed |= foldConditionalConstants(M);')
    link(change,name)
if __name__=='__main__':build_probe()
