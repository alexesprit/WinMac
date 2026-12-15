"""Controlled, synthetic AIR edits to test the cost of masked explicit-LOD sampling."""
from passes import write
from pathlib import Path
import re
root=Path(__file__).resolve().parents[2]
work=root/'msc/artifacts/waves'
def guard(text):
    # The old guarded update is the only user of the extracted component.
    # Split the block after phis. Keep numeric SSA names and repair the
    # back-edge labels. No convergent operation is moved into the branch.
    assert text.count('call { <4 x float>, i8 } @air.sample_texture_2d')==1
    m=re.search(r'^(\d+):[^\n]*\n((?:  %\d+ = phi [^\n]*\n)+)(  %\d+ = add i32 %\.unpack, .*?)^  (%\d+) = select i1 (%\d+), i32 (%\d+), i32 (%\d+)\n  br i1 false, label %(\d+), label %(\d+)',text,re.S|re.M)
    assert m
    label,phis,body,dst,pred,value,previous,back,exit=m.groups()
    assert label==back and '@air.simd' not in body and '  br ' not in body
    assert body.count('sample_texture')==1 and 'store ' not in body and ('  '+pred+' = phi i1') in phis
    phis=phis.replace(', %'+label+' ]',', %sample.end ]')
    replacement=f'''{label}:
{phis}  br i1 {pred}, label %sample.fetch, label %sample.end

sample.fetch:
{body}  br label %sample.end

sample.end:
  {dst} = phi i32 [ {value}, %sample.fetch ], [ {previous}, %{label} ]
  br i1 false, label %{back}, label %{exit}'''
    return text[:m.start()]+replacement+text[m.end():]
def direct(text):
    # Only the synthetic paired offset/compare test where no other work
    # depends on the selection. The descriptor is valid for each lane.
    pattern=r'(%\d+) = call i32 @air.simd_broadcast_first.u.i32\(i32 (%\d+)\)'
    m,=re.finditer(pattern,text)
    assert ('icmp eq i32 %s, %s'%m.groups()) in text
    return text[:m.start()]+m.group(1)+' = add i32 '+m.group(2)+', 0'+text[m.end():]
for case in ('keys','partial','reverse'):
    stem=work/('tex_'+case+'_inner')
    ll=Path(str(stem)+'-typed.original.ll').read_text()
    for name,fn in [('clean',lambda x:x),('guard',guard),('both',direct)]:
        dst=str(work/('tex_'+case+'_'+name))
        new=fn(ll)
        Path(dst+'.input.ll').write_text(new)
        write(str(stem),dst,'function(instcombine,simplifycfg,instcombine,simplifycfg)',new)
