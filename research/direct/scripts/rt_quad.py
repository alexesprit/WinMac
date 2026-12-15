"""Leave both negative fixtures intact and prove the layout correction is scoped."""
from rt_air import *
from rt_graph import sha
class Linear(RT):
    linear_test=True
for name in ('rtcase','rtquad'):
    # Initial reproducer preserved as -rt. Never feed the negative to production.
    target=a/(name+'-rt.metallib')
    old=sha(target) if target.exists() else None
    generate(name,implementation=Linear)
    if old:assert sha(target)==old
    generate(name,suffix='-fixed')
for name in rows:
    src=(a/(name+'.ssa')).read_text()
    assert not (src.startswith('compute 8 4 1') and 'dx.op.sample.f32 ' in src)
print('all retained RT graphs outside 8x4 implicit-sampling case')
