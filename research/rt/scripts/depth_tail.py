"""Control which input table is changed, number of dispatches, and late span."""
from depth_profile import *
import os
from collections import defaultdict
def events(h,profile):
    info=cpu(h,profile,1024,'audit')
    table=defaultdict(list)
    for q in read(stats/(key(h,profile,1024)+'.csv')):
        j,l,x,y,phase,lo,hi,cut=map(int,q.values())
        table[x,y].append((phase,lo,hi,cut))
    assert len(table)==3570
    for values in table.values():
        assert [z for _,lo,hi,_ in values for z in range(lo,hi)]==list(range(68))
        assert all(not p for p,_,_,_ in values[:-1])
    return table,info
def tail(c,route):
    s=remap(c,route,'emit')
    old=f'%emit.zero = icmp eq i32 {c.initial}, 0'
    target='  %emit.v0_3 = insertelement <4 x i32> %emit.v0_2, i32 1, i64 3'
    assert s.count(old)==s.count(target)==1
    return s.replace(old,f'%emit.zero = icmp ult i32 {c.initial}, 68').replace(target,
        f'  %emit.begin = add i32 {c.initial}, 1\n'+target.replace('i32 1,','i32 %emit.begin,'))
def encode(h,route,kind,s,phase):
    dest=samples/f'{h}-{route}-{kind}.metallib'
    if phase=='build':
        orig=lib(h,route).read_bytes()
        if route=='direct':
            from container_air import pack
            bits=sp.check_output(['metal-as','-','-o','-'],input=s.encode())
            if bits[:4]==bytes.fromhex('dec0170b'):bits=bits[20:20+struct.unpack_from('<I',bits,12)[0]]
            data=pack(orig,bits)
        else:data=optimize(orig,'verify',s)[0]
        if dest.is_file():assert data==dest.read_bytes()
        else:
            dest.write_bytes(data);dest.with_suffix('.ll').write_text(s)
            dest.with_suffix('.sha').write_text(sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n')
    assert s==dest.with_suffix('.ll').read_text()
    assert dest.with_suffix('.sha').read_text()==sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n'
    return dest
def assemble(h,route,phase):
    return encode(h,route,'tail',tail(Column(source(h,route)),route),phase)
def compile_msl(src,name):
    p=samples/name
    sp.run(['metal','-fmodules-cache-path='+str(samples/'modules'),'-std=metal3.1','-O3','-c',src,'-o',p.with_suffix('.air')],check=True)
    sp.run(['metallib',p.with_suffix('.air'),'-o',p.with_suffix('.metallib')],check=True)
    sp.run(['metal-opt','-S',p.with_suffix('.air'),'-o',p.with_suffix('.ll')],check=True)
def driver():
    src=(tmp/'driver.mm').read_text()
    src=src.replace('    Inputs in(argv[2],mode);','''    Inputs in(argv[2],mode);
    in.buf.at(24)[576/4]=word(strtof(getenv("STUDY_DISTANCE"),nullptr));
    in.buf.at(24)[592/4]=word(strtof(getenv("STUDY_SCALE"),nullptr));
    in.buf.at(24)[596/4]=word(strtof(getenv("STUDY_SLOPE"),nullptr));
    fprintf(stderr,"config %08x %08x %08x\\n",in.buf.at(24)[576/4],in.buf.at(24)[592/4],in.buf.at(24)[596/4]);''')
    return src.replace('const U repeat=8;','const U repeat=atoi(getenv("STUDY_SETS"));assert(repeat==1 || repeat==8);')
def make_driver(body,name):
    p=samples/(name+'.mm');p.write_text(body)
    for n in (0,1):
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={n}','-I',root/'rt/src','-framework','Foundation','-framework','Metal',p,'-o',samples/f'{name}{n}'],check=True)
def build_post():
    src=(root/'rt/src/store.metal').read_text()
    old='for(uint z=0;z<depth;z++)'
    assert src.count(old)==1
    src=src.replace(old,'for(uint z=p.pos.w-1;z<depth;z++)')
    p=samples/'tail.metal';p.write_text(src)
    compile_msl(p,'tail')
if __name__=='__main__':
    if sys.argv[1]=='build':
        build_post();make_driver(driver(),'tail_host')
    for h in (g,other):
        for route in ('msc','direct'):print(assemble(h,route,sys.argv[1]).name)
