"""Use the same strict two-site controls with the actual WinMac graph edits."""
from prefix_host import *
import coeff_two_sites as study
from prefix_routes import library
from types import FunctionType
gpu=log/'gpu';gpu.mkdir(exist_ok=True)
def variants(stage):
    return {f'{stage}-{owner}-{key}':library(focus+'-'+mode+suffix,stage)
        for owner,suffix in [('stock',''),('both','-own')]
        for mode,key in zip(('off','eq','uge','all'),study.choices)}
def admit(label,n):
    proof=old.prepare(label,n)
    for name in stems():exercise('audit',name,label,n)
    assert proof[0]==old.where_early(label,n,'stock').name
    # The reused run7 manifest stores a basename for the reference set.
    # Mirror only the already admitted CPU output snapshots for check7.
    mirror=gpu/proof[0]
    mirror.mkdir(exist_ok=True)
    for v in (290,292,294):
        src=old.loc/proof[0]/f'ref-{v}.bin'
        ref=mirror/src.name
        if not ref.exists():shutil.copyfile(src,ref)
        assert sha(ref)==sha(src)
    return [str(old.loc/proof[0]),*proof[1:]]
def panel(mode,n,keys):
    for key in keys:admit(key,n)
    env=dict(vars(study),loc=gpu,keyset=variants,prepare=admit)
    for fn in (study.execute,study.sweep):env[fn.__name__]=FunctionType(fn.__code__,env)
    env['sweep'](mode,n,keys)
if __name__=='__main__':
    panel(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or ['uneven',*[x for x in old.legal if x!='uneven']])
