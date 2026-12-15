"""Isolate sign spelling and final integer argument of MSL texture buffer reads."""
from view_device import *
import struct
area=root/'air/artifacts/word'
raw=root/'air/raw/word'
source_dir=root/'air/src'
for f in (area,raw):f.mkdir(exist_ok=True)
host=area/'driver'
src=source_dir/'word.metal'
obj=area/'word.air'
base=obj.with_suffix('.metallib')
arms=['word','u1','u0','s1','s0']
def path(arm):return area/(arm+'.metallib')
def build(task):
    cache='-fmodules-cache-path='+str(area/'modules')
    if task=='run':
        if not host.exists():sp.run(['xcrun','clang','-O2','-fobjc-arc',cache,'-framework','Foundation','-framework','Metal',src.with_suffix('.m'),'-o',host],check=True)
        if not base.exists():
            sp.run(['metal','-std=metal3.1',cache,'-c',src,'-o',obj],check=True)
            sp.run(['metallib',obj,'-o',base],check=True)
    write(raw/'driver.csv','host metal header exe obj lib',[[sha(f) for f in [src.with_suffix('.m'),src,root/'replay/src/archive.h',host,obj,base]]],task)
    original=base.read_bytes();s=lp.typed(lp.unwrap(original))
    call='@air.read_texture_buffer_1d.u.v4i32('
    assert s.count(call)==2
    prefix,=re.findall('(?m)^  .*?call .*?('+re.escape(call)+r'[^\n]*?, i32 %\d+, i32 )1\)',s)
    entries=[]
    for arm in arms:
        p=path(arm)
        if arm!='word':
            t=s.replace(prefix+'1)',prefix+arm[1]+')').replace(call,call.replace('.u.','.'+arm[0]+'.'))
            assert t.count('@air.read_texture_buffer_1d.'+arm[0]+'.v4i32')==2
            z=sp.check_output([lp.metal(),'-passes=verify','-o','-','-'],input=t.encode())
            rebuilt=lp.pack(original,lp.word(z))
            if task=='run' and not p.exists():p.write_bytes(rebuilt)
            assert p.read_bytes()==rebuilt
        text=lp.typed(lp.unwrap(p.read_bytes()))
        if task=='run' and not p.with_suffix('.ll').exists():p.with_suffix('.ll').write_text(text)
        assert p.with_suffix('.ll').read_text()==text
        entries.append([arm,sha(p),sha(p.with_suffix('.ll'))])
    write(raw/'libraries.csv','arm lib text',entries,task)
    print('compiled',len(entries))
def validate(blob,arm):
    data=iter(struct.iter_unpack('<8I',blob))
    for n in [1,7,8,31,32,257,4096,32768,65536]:
        edges=[0,n-1,n,n+1,n+7,n*2,0x40000000,0x7fffffff,0x80000000,0xfffffffd,0xfffffffe,0xffffffff]
        failures=[0]*4;invalid=0;count=0
        for i in [*range(n),*edges]:
            row=next(data)
            expected=((i*2654435761)&0xffffffff)^0x91d23b9d if i<n else 0
            assert row[4:]==(i,int(i<n),expected,n),(arm,n,i,row)
            invalid+=i>=n;count+=1
            for j,value in enumerate((expected,0,0,1)):failures[j]+=int(row[j]!=value)
        yield [arm,n,count,invalid,*failures]
    assert next(data,None) is None
def device(task):
    if task=='run':locked=lock()
    data=[];meta=[]
    for arm in arms:
        p=path(arm);result=raw/(arm+'.bin')
        if task=='run' and not result.exists():
            with (raw/(arm+'.log')).open('w') as stream:
                sp.run([host,p,result],stdout=stream,stderr=stream,check=True,timeout=60)
            sp.run([root/'agx/scripts/extract',str(p)+'.archive'],check=True,stdout=sp.DEVNULL)
        lib=ed.info(p);native=lib['main']
        item=list(validate(result.read_bytes(),arm))
        print(arm,len(native),sha(native)[:16],*[sum(r[j]for r in item)for j in range(2,8)],flush=True)
        data.extend(item)
        meta.append([arm,sha(result),sha(p),sha(Path(str(p)+'.archive')),len(native),sha(native)])
    write(raw/'native.csv','arm data lib archive bytes main',meta,task)
    write(raw/'checks.csv','arm width total oob x y z w',data,task)
    assert all(r[4]==0 for r in data)
if __name__=='__main__':
    task,action=sys.argv[1:]
    assert task in ('run','audit') and action in ('build','device')
    (build if action=='build'else device)(task)
