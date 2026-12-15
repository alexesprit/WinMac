"""Fresh strict pipelines from previously measured libraries and archives."""
from sibling_timer import *
def build_readers():
    host=type(device.buildhost)(device.buildhost.__code__,dict(vars(device),space=home),argdefs=device.buildhost.__defaults__)
    for k in ('panel6','panel8'):
        s=(home/(k+'.mm')).read_text()
        s=subst(s,'#include "../../replay/src/archive.h"',(rt/'sibling_reload.inc').read_text())
        host(s,'warm-'+k)
def cache(h,order,key,clock):
    src=logs/f'clock-{h[:4]}-{cohort(h)}u32-256-a'
    if not clock or (order=='a' and key==cohort(h)+'u32'):return None
    assert (src/'results.csv').exists()
    return src
if __name__=='__main__':build_readers()
