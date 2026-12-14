"""Transfer-function unit tests on fragments. Replay and full programs test real valid IR."""
from demand import Graph

def eligible(*body):
    g=Graph("define void @entry() {\n  %x = select i1 %isnan, i32 %nan, i32 %native\n  "+
            "\n  ".join(body)+"\n  ret void\n}")
    g.narrow={'%x'}
    return g.packed('%x')[0]

consume=['%i = trunc i32 %x to i16','%h = bitcast i16 %i to half',
         '%f = call float @air.convert.f.f32.f.f16(half %h)']
store='store i32 %x, i32* %ptr'
assert eligible(*consume)
assert not eligible(*consume,store)
assert not eligible(*consume[:-1],'%f = call float @other(half %h)')
assert not eligible(*consume,'%p = icmp eq i32 %x, 32257')
assert not eligible('%lo = and i32 %x, 511')
assert not eligible('%y = or i32 %x, %unknown')
assert not eligible('%y = lshr i32 %x, 15')
assert not eligible('%y = shl i32 %x, 8')
assert not eligible('%y = ashr i32 %x, 16')
assert eligible('%y = and i32 %x, -65536','store i32 %y, i32* %ptr')
assert eligible('%y = shl nuw i32 %x, 16','%z = trunc i32 %y to i16','store i16 %z, i16* %ptr')
assert not eligible('%y = shl nuw i32 %x, 16','%z = shl nuw i32 %y, 16')
pack=['%b = and i32 %other, -65536','%p = or i32 %b, %x','%y = phi i32 [ %p, %a ], [ %z, %loop ]',
      '%z = select i1 %pred, i32 %y, i32 1']
assert eligible(*pack,'%o = lshr i32 %y, 16','store i32 %o, i32* %ptr')
assert not eligible(*pack,'store i32 %z, i32* %ptr')
assert not eligible(*pack,'store i32 %p, i32* %ptr')
print('15 transfer tests passed')
