"""Permute the input tile array only. Original 86x43x72 textures and program."""
from column import *
def host():
    s=(out/'isolated.mm').read_text()
    s=s[:s.index('    for(U slot:{283,284})')]+s[s.index('    auto dev=MTLCreate'):]
    i=s.index('            if(idx==283 || idx==284){')
    j=s.index('            if(!l)check([values writeToFile:path',i)
    s=s[:i]+s[j:]
    s=s.replace('        auto prep=[q commandBuffer];',r'''        NSString *tag=[[@(argv[6+i]) lastPathComponent] stringByDeletingPathExtension];
        NSMutableData *order=[NSMutableData dataWithLength:cb.length];
        U *list=(U*)order.mutableBytes;
        bool seen[1024]={};
        for(U id=0;id<1024;id++){
            U x=id%32,y=id/32;
            if([tag hasSuffix:@"-col"])std::swap(x,y);
            else if([tag hasSuffix:@"-block"]){
                x=id%4+4*(id/32%8);y=id/4%8+8*(id/256);
            } else if([tag hasSuffix:@"-morton"]){
                x=y=0;
                for(U b=0;b<5;b++){
                    y|=((id>>(2*b))&1)<<b;
                    x|=((id>>(2*b+1))&1)<<b;
                }
            } else if([tag hasSuffix:@"-random"]){
                U p=(677*id+19)%1024;x=p%32;y=p/32;
            } else assert([tag isEqualToString:@"msc"]);
            U index=x+32*y;
            assert(!seen[index]);seen[index]=true;
            list[id]=in.classes.at(index);
        }
        memcpy(cb.contents,list,cb.length);
        if(trial==0){
            NSString *path=[dest stringByAppendingPathComponent:[tag stringByAppendingString:@".list"]];
            check([order writeToFile:path atomically:YES],path);
        }
        auto prep=[q commandBuffer];''')
    (out/'order.mm').write_text(s)
    for n in [0,1]:
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={n}','-I',root/'rt/src','-framework','Foundation','-framework','Metal',out/'order.mm','-o',out/f'order{n}'],check=True)
def check(tag):
    from column_replay import audit
    rows=audit(tag,'audit');data=[]
    assert len(set(x[-1] for x in rows))==1
    for row in rows:
        kind=row[3]
        seq=struct.unpack('<1024I',(out/tag/(kind+'.list')).read_bytes())
        assert sorted(seq)==[x+256*y for y in range(32) for x in range(32)]
        if kind=='msc':assert list(seq)==sorted(seq)
        data.append(seq)
    assert len(set(data))==len(rows)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='host':host()
        else:check(arg)
