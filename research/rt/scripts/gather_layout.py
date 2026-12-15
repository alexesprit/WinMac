"""Reorder complete scalar records and the CPU reference by the same permutation.
All six cases visit exactly the same volume taps, once each, per texture.
"""
import gather_run as driver
from gather_order import *
import random,shutil
from contextlib import contextmanager
base=folder/'layout'
names=['rows','8x4','4x4x2','8x4-inverse','rows-random','8x4-random']
def generate(c):
    groups=list(range(1024))
    if c==3:
        inv=pow(677,-1,1024)
        groups=[((i-19)*inv)%1024 for i in groups]
    if c>=4:random.Random(122).shuffle(groups)
    def index(g,l):
        if c in (0,4):return g*32+l
        if c==2:
            x=(g%8)*4+l%4
            y=(g//8%8)*4+l//4%4
            z=(g//64)*2+l//16
        else:
            x=(g%4)*8+l%8
            y=(g//4%8)*4+l//8
            z=g//32
        return x+32*(y+z*32)
    indices=[index(g,l) for g in groups for l in range(32)]
    assert sorted(indices)==list(range(32768))
    return indices
def ordered(b,indices):
    return b''.join(b[i*64:i*64+64] for i in indices)
def layout(write=False):
    base.mkdir(exist_ok=True)
    files=['run','textures.bin','tables.bin',*[v+'.metallib' for v in modes]]
    for name in files:
        if write:shutil.copy2(folder/name,base/name)
        assert sha(folder/name)==sha(base/name)
    for c in range(6):
        for prefix in ('','ref-'):
            b=(folder/(prefix+'0.bin')).read_bytes()
            expected=ordered(b,generate(c))
            path=base/(prefix+str(c)+'.bin')
            if write:path.write_bytes(expected)
            assert path.read_bytes()==expected
@contextmanager
def local():
    driver.folder=base
    try:yield
    finally:driver.folder=folder
def check(label):
    with local():driver.verify(label)
    s=r/label;anchor=(r/'gather0/0-original.bin').read_bytes()
    for c in range(6):
        expect=ordered(anchor,generate(c))
        for v in modes:assert (s/f'{c}-{v}.bin').read_bytes()==expect
    print(label,'42 preserved results against reordered first run')
def go(label):
    reverse=label.endswith('rev')
    with local():
        driver.run(label,'543210' if reverse else '012345',modes[::-1] if reverse else modes,14,8)
    check(label)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='build':layout(True)
        elif k in ['glayout','glayout-rev']:go(k)
        elif k=='check':
            layout()
            for label in ['glayout','glayout-rev']:check(label)
        else:raise ValueError(k)
