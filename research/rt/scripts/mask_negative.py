"""Mutate proof conditions in memory. None of the malformed text is submitted."""
from mask_fixture import *
def test():
    n=0
    for tag,_ in controls():
        src=(d/(tag+'.ll')).read_text()
        for action in ['broadcast','lane']:
            alt,w=rewrite(src,action)
            assert len(w)==1 and rewrite(alt,action)==(alt,[])
        tests=[('and i32 %61, %.unpack','and i32 %61, %35'),
               ('icmp ne i32 %62, 0','icmp eq i32 %62, 0'),
               ('xor i32 %61, %56','or i32 %61, %56'),
               ('icmp eq i32 %56, %61','icmp ne i32 %56, %61'),
               ('shl i32 1, %60','shl i32 2, %60'),
               ('%it = phi i32 [ 0,','%it = phi i32 [ 1,'),
               ('%step = add i32 %it, 1','%step = add i32 %it, 2'),
               ('%31, %30 ], [ %150','%32, %30 ], [ %150'),
               ('[ %51, %50 ]','[ %52, %50 ]'),
               ('shl i32 %35, 5','shl i32 %it, 5'),
               ('add i32 %59, %65','add i32 %56, %65'),
               ('load float, float addrspace(1)* %78','load volatile float, float addrspace(1)* %78'),
               ('@air.rsqrt.f32(float %121)','@air.simd_sum.f32(float %121)'),
               ('  %65 =','  call void @air.wg.barrier(i32 2, i32 1)\n  %65 ='),
               ('  %65 =','  store i32 1, i32 addrspace(1)* %fake\n  %65 ='),
               ('  %65 =','  %extra = load i32, i32 addrspace(2)* %fake\n  %65 =')]
        if tag.endswith('1'):
            tests += [('%cnt = phi i32 [ 0,','%cnt = phi i32 [ 1,'),
                      ('%inc = add i32 %cnt, 1','%inc = add i32 %cnt, 2'),
                      ('i32 7, label %base','i32 7, label %43')]
        for a,b in tests:
            v=src.replace(a,b,1)
            assert v!=src,(tag,a)
            assert rewrite(v)==(v,[]),(tag,a)
            n+=1
    print(n,'mutants refused, eight idempotence checks')
if __name__=='__main__':test()
