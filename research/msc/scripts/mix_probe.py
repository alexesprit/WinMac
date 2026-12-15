"""Generate private mixed-format inputs and check original SSA on the host first."""
from sign_choose import *
import family_typed as ft
import struct,json,hashlib
from pathlib import Path
mix=art/'mixed'
rawmix=logs/'mixed'
replace=fd.model.replace
primary=full[0]
def line(b):return ''.join('i' if b&m else 'f'for m in [1,2])
def valid(h):
    assert h in full
    ft.verify_extra(h)
    assert fd.family.index(h)%2 in (0,1)
    return fd.authorize(h,'short',1)
def header():
    text=ft.payload()
    # All class entries have a finite normal float bit pattern. The two
    # coordinate bytes stay untouched. Unused RGBA alpha is already stamped.
    key='buf[999].resize(8192);buf[999][273]=buf[999][21]=0x80000000u;'
    return replace(text,key,r'''buf[999].resize(8192);
        assert(getenv("MIX_BITS"));
        unsigned key=strtoul(getenv("MIX_BITS"),nullptr,10);
        assert(key<4 && !extra.empty());
        buf.at(999)[273]=(key&1u)<<31;
        buf.at(999)[21]=((key>>1)&1u)<<31;
        for(auto &x:classes){
            assert(x<65536);x|=0x3f800000u;
            assert(std::isnormal(number(x)));
        }
        for(auto &p:extra){
            assert(p[0]==0 && p[1]==0 && p[2]==0 && std::isnormal(number(p[3])));
        }''')
def model():
    text=ft.interpreter()
    text=replace(text,'static V trace[1024*32];','static V trace[1024*32*2];')
    for slot,label in [(21,'extra-type'),(273,'wrong-type')]:
        text=replace(text,f'if(!d[1])issue("{label}");',
                    f'if(d[1]!=(in.buf.at(999)[{slot}]>>31))issue("{label}");')
    return replace(text,'v={in.classes.at(a),0,0,0};break;',r'''v={in.classes.at(a),0,0,0};
            {V &row=trace[32*1024+32*grp+lane];row[d[1]]++;row[2]+=a;row[3]+=v[0];}break;''')
def files(task,mapping):
    for file,text in mapping.items():
        if task=='run' and not file.exists():file.write_text(text)
        assert file.read_text()==text,file
def build_cpu(task):
    if task=='run':
        for directory in mix,rawmix:directory.mkdir(exist_ok=True)
    check_driver()
    source=mix/'cpu.cpp';payload=mix/'stamped.hpp';exe=mix/'cpu'
    files(task,{source:model(),payload:header()})
    if task=='run' and not exe.exists():
        sp.run(['xcrun','clang++','-ffp-contract=off','-std=c++17','-O3','-I',fm,source,'-o',exe],check=True)
    write(rawmix/'cpu-build.csv','source header ops exe',[[sha(source),sha(payload),sha(fm/'ops.h'),sha(exe)]],task)
def build_key(h,b):
    return encode({4:16*32,5:272*32},{273:(b&1)<<31,21:((b>>1)&1)<<31})
def ready(task,h):
    build_cpu(task)
    _,env=valid(h)
    modelkey='wide-'+fd.model.casekey(h,'short',1,1024)
    prior=fd.model.rm/modelkey
    meta=json.loads((prior/'meta.json').read_text())
    assert meta['env']==env
    data=[]
    for b in range(4):
        label=line(b)
        stamp=h+'-'+label
        dest=mix/(stamp+'.bin');ev=rawmix/(stamp+'.csv');log=rawmix/(stamp+'.log')
        cmd=meta['cmd'].copy();cmd[0]=str(mix/'cpu');cmd[5]=str(dest)
        runenv={**env,'MIX_BITS':str(b)}
        if task=='run' and not dest.exists():
            with ev.open('x')as f,log.open('x')as e:
                sp.run(cmd,env={**os.environ,**runenv},timeout=120,stdout=f,stderr=e,check=True)
        assert sha(ev)==sha(prior/'events.csv')
        diag=log.read_text().splitlines()[-1]
        assert 'bad=0 nonuniform=0' in diag and 'extra=150436' in diag
        expected=dest.read_bytes()
        assert len(expected)==1048576
        vals=list(struct.iter_unpack('<4I',expected))
        rgba,cl=vals[:32768],vals[32768:]
        expected_class=[]
        for i in range(32768):
            g=i//32
            expected_class.append((1-(b&1),b&1,g,0x3f800000|(g%32)|((g//32)<<8)))
        assert cl==expected_class,(label,cl[:3])
        z=list(map(sum,zip(*rgba)))
        assert z[:2]==([0,150436] if b&2 else [150436,0])
        assert z[2] and z[3]
        if not b:orig=rgba
        assert all((x[2:]==y[2:] and sum(x[:2])==sum(y[:2]))for x,y in zip(orig,rgba))
        snap=store(task,h,'mix-'+label,build_key(h,b))
        data.append([label,b,sha(ev),sha(log),sha(dest),sha(snap),*z,*map(sum,zip(*cl)),json.dumps(runenv),json.dumps(cmd)])
        print(h[:4],label,*data[-1][6:14],flush=True)
    write(rawmix/(h+'-cpu.csv'),'label bits events log trace snapshot rgba_f rgba_i rgba_index rgba_stamp list_f list_i list_index list_data env cmd',data,task)
if __name__=='__main__':
    task,action,*prefix=sys.argv[1:]
    assert task in ('run','audit') and action in ('cpu','build')
    if action=='build':build_cpu(task)
    else:
        for h in full:
            if h[:4] in prefix or (not prefix and h==primary):ready(task,h)
