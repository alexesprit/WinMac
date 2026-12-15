"""A controlled change of physical layout. Both variants use 86x43x86."""
from column import *
def rotate(s):
    count=0;rows=[]
    for line in s.splitlines():
        if 'call void @air.write_texture_3d.v4f32' in line:
            point=one(line,r', <3 x i32> (%[\w.]+), <4 x float>')
            tmp=f'%axes.rot{count}'
            rows.append(f'  {tmp} = shufflevector <3 x i32> {point}, <3 x i32> undef, <3 x i32> <i32 2, i32 1, i32 0>')
            line=swap(line,{point:tmp});count+=1
        rows.append(line)
    assert count in (4,10)
    return '\n'.join(rows)+'\n'
def host():
    code=(a/'serial.mm').read_text()
    def apply(x,y):
        nonlocal code
        assert code.count(x)==1
        code=code.replace(x,y)
    insert='    Inputs in(argv[2],mode);'
    apply(insert,insert+'''
    for(U slot:{283,284}){
        auto &im=in.tex.at(slot);
        assert(im.kind==4100 && im.w==86 && im.h==43 && im.d==72);
        V init=im.data.at(0);
        for(auto &x:im.data)assert(x==init);
        im.d=86;im.data.resize(im.w*im.h*im.d,init);
    }''')
    apply('idx==285 || idx==290','idx==285 || idx==290 || idx==283 || idx==284')
    old='            auto values=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];'
    # The non-counter path is removed for the host with a different shape.
    first=code.index(old)
    code=code[:first]+code[first:].replace(old,r'''            auto values=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];
            if(idx==283 || idx==284){
                bool swapXZ=[@(argv[6+i]) hasSuffix:@"-axis.metallib"];
                if(!l)check([values writeToFile:[path stringByAppendingString:@".physical"] atomically:YES],path);
                if(swapXZ)for(U z=0;z<86;z++)for(U y=0;y<43;y++)for(U x=0;x<z;x++){
                    std::swap(im.data.at(im.address(x,y,z)),im.data.at(im.address(z,y,x)));
                }
                U end=86*43*72;
                for(U n=end;n<im.data.size();n++)assert(im.data[n]==in.tex.at(idx).data[0]);
                values=[NSData dataWithBytesNoCopy:im.data.data() length:16*end freeWhenDone:NO];
            }''',1)
    (out/'axis.mm').write_text(code)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-DWHOLE_COUNTERS','-I',root/'rt/src','-framework','Foundation','-framework','Metal',out/'axis.mm','-o',out/'axis'],check=True)
if __name__=='__main__':host()
