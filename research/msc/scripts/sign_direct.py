"""Do not change the ordinary direct backend's library locations in its source."""
from pathlib import Path
from types import FunctionType
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
import rt_air
art=root/'msc/artifacts/view'
build=FunctionType(rt_air.generate.__code__,dict(vars(rt_air),a=art),argdefs=rt_air.generate.__defaults__)
for name in sys.argv[1:]:
    assert (art/(name+'.ssa')).is_file()
    build(name)
