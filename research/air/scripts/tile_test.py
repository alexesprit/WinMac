"""Exercise the selection boundaries. Negative text mutants are never submitted."""
from tile import *
def test():
    for name in ['stock-exact','view-bounded-relaxed-local']:
        assert (out/(name+'-tile2.metallib')).read_bytes()==(out/(name+'_inner2.metallib')).read_bytes()
    text=(out/'scope-off-typed.original.ll').read_text()
    altered,_,desc=select(text)
    assert desc==dict(trips=8,loads=32,fmas=64,lines=2114)
    assert select(altered)[0]==altered
    block,=blocks(text)
    head,lines,at,branch=block
    original='\n'.join(lines)
    def expect(body,positive=False):
        incoming=text.replace(original,body)
        result,_,shape=select(incoming)
        assert incoming!=text and bool(shape)==positive
        if not positive:assert result==incoming
        return shape
    for marker in ['store i32 1, i32 addrspace(3)* %z','call void @air.wg.barrier(i32 2, i32 1)',
                   'fence seq_cst','%a = call i32 @air.simd_ballot.i32(i1 true)','%a = call i32 %fn()',
                   '%a = load i32, i32 addrspace(1)* %ptr','%a = load volatile i32, i32 addrspace(3)* %ptr']:
        expect('  '+marker+'\n'+original)
    for old,new in [('phi i32 [ 0','phi i32 [ 1'),('add i32','add nuw i32'),('icmp eq i32','icmp ne i32'),
                    ('icmp ugt i32','icmp sgt i32'),('or i1 ','xor i1 '),('addrspace(3)*','addrspace(1)*'),
                    ('@air.fma.f32','@air.fast_pow.f32'),('br i1','switch i1')]:
        expect(original.replace(old,new))
    cmp=next(line for line in lines if 'icmp eq i32' in line and line.endswith(', 16'))
    for bound in [0,3,6,7,12,17,128]:
        expect(original.replace(cmp,cmp[:-2]+str(bound)))
    for bound in [8,32,64]:
        s=expect(original.replace(cmp,cmp[:-2]+str(bound)),True)
        assert s['trips']==bound//2
    # No dependence on the original numeric SSA identifiers.
    remapped=re.sub(r'%(\d+)',lambda m:'%var'+m[1],text)
    remapped=re.sub(r'^(\d+):',r'var\1:',remapped,flags=re.M)
    assert select(remapped)[2]==desc
    print('22 negative text controls, 3 trip variants, idempotence, renamed IDs and two byte-identical libraries')
def panel():
    import csv
    sys.path.insert(0,str(root/'rt/scripts'))
    from series import hot,file
    with (root/'air/raw/tile-scan.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('id loops eligible reasons'.split())
        for h in hot:
            text=file(h,'-typed.original.ll').read_text()
            result,stats,desc=select(text)
            w.writerow([h,sum(stats.values()),int(bool(desc)),json.dumps(stats,sort_keys=True)])
    print('complete')
if __name__=='__main__':test();panel() if '--scan' in sys.argv else None
