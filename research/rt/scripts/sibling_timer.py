"""One panel of eight libraries. Keep 48 total encoder timing intervals."""
from sibling_case import *
def build(ns):
    host=type(device.buildhost)(device.buildhost.__code__,dict(vars(device),space=home),argdefs=device.buildhost.__defaults__)
    p=home/'timer8.mm' if ns==8 else b/'timer.mm'
    s=p.read_text()
    s=subst(s,'count<=6 && groups==256','count==8 && runs==48 && groups==256')
    s=subst(s,'    auto cmd=[q commandBuffer];\n    const int pre',r'''    NSMutableArray<id<MTLBuffer>> *guards=[NSMutableArray array];
    auto guard=images[@294];
    check(guard && guard.width==128 && guard.height==64 && guard.pixelFormat==MTLPixelFormatRGBA32Float,@"guard image");
    for(U i=0;i<count;i++){
        auto copy=[dev newBufferWithLength:16*128*64 options:0];
        check(copy!=nil,@"guard copy");[guards addObject:copy];
    }
    auto cmd=[q commandBuffer];
    const int pre''')
    s=subst(s,'            [snap endEncoding];',r'''            [snap copyFromTexture:guard sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
                sourceSize:MTLSizeMake(128,64,1) toBuffer:guards[i] destinationOffset:0
                destinationBytesPerRow:16*128 destinationBytesPerImage:0];
            [snap endEncoding];''')
    s=subst(s,'            transfer(images[@(idx)],im,false);',r'''            check(idx==294 && guards[i].length==im.data.size()*16,@"guard layout");
            memcpy(im.data.data(),guards[i].contents,guards[i].length);''')
    host(s,'panel'+str(ns))
if __name__=='__main__':
    for ns in (6,8):build(ns)
