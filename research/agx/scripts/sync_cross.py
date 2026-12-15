"""Extend the first cross.py study to probes and replay variants without regenerating it."""
from pathlib import Path
# Reuse cross.py definitions and CSV header. It has a top-level driver for the first study.
code=Path(__file__).with_name('cross.py').read_text().partition('\nfor n in cases:')[0]
assert 'def compile_one' in code and code.endswith('split())')
exec(compile(code,'cross.py','exec'))
out=a/'cross-sync';out.mkdir(exist_ok=True)
op=a/'operands'
for pat in ['sy_*','twide_*','tm_*','scope/grid_*']:
    for lib in sorted(op.glob(pat+'.metallib')):
        compile_one(lib.stem,lib,'test',lib.with_suffix('.bin').read_bytes())
for family,names,limit in [
    ('msc/artifacts/waves',[f'large_{p}_v{v}_{k}' for v in [0,2] for p in ['pair','chain','diamond','odd'] for k in ['nounroll','un4','un16']],None),
    ('replay/artifacts',[p+q for p in ['stock-exact','stock-exact-local','view-bounded-relaxed-local'] for q in ['','_inner2','_inner4']],256)]:
    for n in names:
        lib=base.parent/family/(n+'.metallib')
        b=lib.read_bytes();entry=b[b.index(b'NAME')+6:].split(bytes(1))[0].decode()
        compile_one(n,lib,entry,Path(str(lib)+'.archive.bin').read_bytes(),limit)
