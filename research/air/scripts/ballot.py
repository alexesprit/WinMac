"""Controlled AIR experiment on the matched heap and flat synthetic ABIs."""
from passes import *
import re
root=Path(__file__).resolve().parents[2]
d=root/'msc/artifacts/waves'
msl=root/'agx/artifacts/operands'
def adjust(s,op,variant):
    if variant=='identity':return s
    cond=r'  (%[-.\w]+) = icmp eq i32 (%[-.\w]+), 0\n  br i1 \1, label %[-.\w]+, label %[-.\w]+'
    gate,=re.finditer(cond,s)
    off=gate.group(1)
    kind=r'^  (%[-.\w]+) = ((?:tail )?call i(32|64) @air.simd_(?:ballot|active_threads_mask)\.i(?:32|64)\()([^)]*)\)(.*)$'
    m,=re.finditer(kind,s,re.M)
    reg,call,bits,arg,attrs=m.groups()
    assert gate.end()<m.start()
    # Both programs compute a pure comparison of a loaded word. The only
    # instructions cloned to the parent are an integer mask and comparison.
    body=f'  %participates = xor i1 {off}, true\n'
    if op=='vote':
        pred=arg.split()[1]
        mask_id,=re.findall('  '+re.escape(pred)+r' = icmp ne i32 (%[-.\w]+), 0',s)
        src,=re.findall('  '+re.escape(mask_id)+r' = and i32 (%[-.\w]+), 8\n',s)
        assert s.index('  '+src+' =')<gate.start()
        body+=f'  %bit = and i32 {src}, 8\n  %test = icmp ne i32 %bit, 0\n  %chosen = and i1 %test, %participates\n'
    else:
        assert arg=='i1 true' or arg==''
        body+='  %chosen = or i1 %participates, false\n'
    old=call
    if arg=='':call=call.replace('simd_active_threads_mask','simd_ballot')
    expr=call+'i1 %chosen)'+attrs
    if variant=='inside':result=s[:m.start()]+body+f'  {reg} = '+expr+s[m.end():]
    elif variant=='parent':
        i=s.index('  br i1 ',gate.start())
        body+='  %from.parent = '+expr+'\n'
        result=s[:i]+body+s[i:m.start()]+f'  {reg} = or i{bits} %from.parent, 0'+s[m.end():]
    else:raise ValueError(variant)
    if call!=old:
        result=result.replace('declare i64 @air.simd_active_threads_mask.i64()', 'declare i64 @air.simd_ballot.i64(i1)')
    return result
def names():
    for abi in ('heap','flat'):
        for op in ('vote','active'):
            for v in ('identity','inside','parent'):
                yield f'{abi}_{v}_{op}',op,abi,v
def flat(src,dest,ll):
    # Runtime AIR v2.8 wrappers have four contiguous tables after the bitcode.
    # Stage the existing typed writer with a single enclosing trailer offset.
    b=bytearray(Path(str(src)+'.metallib').read_bytes())
    p=get(b,72);end=p+get(b,80)
    fields=[b.index(t+b'\x10\0',88,p)+6 for t in (b'HSRP',b'HDYN',b'RLST',b'SLST')]
    cursor=end
    for k in fields:
        assert get(b,k)==cursor
        cursor+=get(b,k+8)
    assert cursor==len(b)
    old=b[:]
    put(b,fields[2],end)
    blob,text=optimize(bytes(b),'function(dce)',ll)
    delta=len(blob)-len(old)
    for k in fields:put(blob,k,get(old,k)+delta)
    assert blob[end+delta:]==old[end:]
    unwrap(blob)
    Path(str(dest)+'.metallib').write_bytes(blob)
    Path(str(dest)+'.ll').write_text(text)
    print('runtime tables',dest.name,len(blob),delta)
def build():
    for name,op,abi,v in names():
        src=d/('branch_'+op) if abi=='heap' else msl/('d1_'+op)
        text=Path(str(src)+('-typed.original.ll' if abi=='heap' else '.ll')).read_text()
        ll=adjust(text,op,v)
        dest=d/name
        Path(str(dest)+'.input.ll').write_text(ll)
        if abi=='flat':flat(src,dest,ll)
        else:write(str(src),str(dest),'function(dce)',ll)
if __name__=='__main__':
    if '--run' in sys.argv:
        sys.path.insert(0,str(root/'msc/scripts'))
        from waves_run import run
        run([(n,k,abi) for n,k,abi,_ in names()],'wave-air')
    else:build()
