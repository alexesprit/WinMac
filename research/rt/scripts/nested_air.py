"""Causal AIR controls on one graph. Never dispatch outer-only without the CPU negative model."""
from nested_admit import *
import resolve_observe as ir
stages=('msc','direct')
edits={
 'msc':[(22145,22144),(22146,22144),(22154,22153),(23457,23443),(23473,23435),(23476,23446)],
 'direct':[(32249,32246),(32251,32246),(32289,32256),(33783,33765),(33803,33757),(33807,33768)]}
def path(stage,k):
    return ir.paths[stage] if k=='stock' else atlas/f'{stage}-{k}.metallib'
def make(stage,k):
    src=ir.code(stage)
    a,i=policies[k]
    prefix='%' if stage=='msc' else '%v'
    val=lambda n:prefix+str(n)
    cnt=0
    for j,(out,arg) in enumerate(edits[stage]):
        op='or' if j<2 else 'broadcast_first'
        text=f'  {val(out)} = call i32 @air.simd_{op}.u.i32(i32 {val(arg)})\n'
        assert src.count(text)==1
        if a if j<3 else i:
            src=src.replace(text,f'  {val(out)} = or i32 {val(arg)}, 0\n')
            cnt+=1
    assert cnt==3*sum((a,i))
    assert src.count('call i32 @air.simd_or.')==14-2*a
    assert src.count('call i32 @air.simd_broadcast_first.')==17-a-3*i
    ir.emit(stage,src,path(stage,k))
    print(stage,k,cnt,path(stage,k).stat().st_size)
def host():
    fn=device.buildhost
    host=FunctionType(fn.__code__,dict(vars(device),space=atlas),argdefs=fn.__defaults__)
    src=(b/'device.mm').read_text()
    src=subst(src,'#include "../../replay/src/archive.h"',(rt/'sibling_reload.inc').read_text())
    host(src,'reuse')
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='host':host()
        if k=='prepare':
            for stage in stages:
                for m in list(policies)[1:]:make(stage,m)
