"""Verify that moving an entire output changes the address region only."""
from fpview_hold import hold
from field_swaps import swap
from fpview import regions
from operands import *
with (base/'raw/store-field.csv').open('w',buffering=1) as f:
    w=csv.writer(f);w.writerow('base moved start delta output'.split())
    for extra in (False,True):
        for dst,_,expected in hold(extra):
            src=dst[5:]
            if src not in ('f0122','h0210','fs0121','hs1102'):continue
            item,=regions(raw(src));end=item.offset+item.length
            step=int(dst[4])
            assert raw(dst)[end+1]==step%4
            assert (raw(dst)[end+3]^raw(src)[end+3])==(step//4)*32
            got=swap(src,dst,expected,'move',{end+1:3,end+3:32})
            w.writerow([src,dst,end,step,got])
