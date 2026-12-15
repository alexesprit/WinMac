"""Differentiate actual active-lane choice on the intact Resolve gate."""
from resolve_device import *
ob=dest/'observe';rr=out/'observe'
for p in (ob,rr):p.mkdir(exist_ok=True)
stages=['msc','direct']
def expected(m):
    image=reference(256,m)
    records=bytearray(b'\xba'*(16*8192))
    stats=Counter()
    for group in range(256):
        values={}
        for lane in range(32):
            i=32*group+lane
            j=(i*73+11)&8191 if m else i
            if image[16*j:16*j+16]==struct.pack('<4f',0,0,0,1):
                values[lane]=j%128+1
        if not values:continue
        stats['waves']+=1;stats['active']+=len(values)
        f=min(values);stats['nonzero']+=f!=0
        mask=sum(1<<i for i in values)
        for l,x in values.items():struct.pack_into('<4I',records,16*(32*group+l),mask,f,x,values[f])
    return image,bytes(records),stats
def hosts():
    s=(rt/'resolve_inputs.hpp').read_text().replace('        buf.at(68).at(1808/4)=1;', '''        for(U i=0;i<128;i++)views.at(278).at(i*3+1)=i+1;
        // Even a wrong first index cannot take an out-of-bounds 14-bit offset.
        buf.at(52).resize((16384*116)/4,0);
        buf.at(68).at(1808/4)=1;''')
    (ob/'observed.hpp').write_text(s)
    cpu=(dest/'resolve_cpu.cpp').read_text().replace('resolve_inputs.hpp','observed.hpp')
    cpu=cpu.replace('static W regs','static U trace[8192][4];\nstatic W regs')
    cpu=cpu.replace('++invocations;', '''++invocations;
                if(ops[ip].k==1722){
                    U *dst=trace[grp*32+lane];assert(dst[0]==0xbabababa);
                    for(auto k:{1719,1721,1677,1722})*dst++=U(regs[k][lane]);
                }''')
    cpu=cpu.replace('    for(grp=0;', '    memset(trace,0xba,sizeof(trace));\n    for(grp=0;')
    cpu=cpu.replace('    if(strcmp(argv[5],"-")){','''    if(strcmp(argv[5],"-")){
        FILE *f=fopen((std::string(argv[5])+"/ref.bin").c_str(),"wb");assert(f);
        assert(fwrite(trace,sizeof(trace),1,f)==1);fclose(f);''')
    (ob/'cpu.cpp').write_text(cpu)
    host=(dest/'device.mm').read_text().replace('resolve_inputs.hpp','observed.hpp')
    host=host.replace('    auto heap=', '''    auto trace=[dev newBufferWithLength:8192*16 options:0];
    h[310]={trace.gpuAddress,0,trace.length};
    auto heap=''')
    host=host.replace('        [e setComputePipelineState:', '''        memset(trace.contents,0xba,trace.length);
        [e useResource:trace usage:MTLResourceUsageWrite];
        [e setComputePipelineState:''')
    host=host.replace('        check(samplers.count', '''        NSString *traceFile=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"trace-%u.bin",i]];
        auto snapshot=[NSData dataWithBytes:trace.contents length:trace.length];
        if(!trial)check([snapshot writeToFile:traceFile atomically:YES],traceFile);
        else check([snapshot isEqualToData:[NSData dataWithContentsOfFile:traceFile]],traceFile);
        check(samplers.count''')
    (ob/'device.mm').write_text(host)
    common=['xcrun','clang++','-O2','-std=c++17','-ffp-contract=off','-I',rt,'-I',dest]
    sp.run(common+[ob/'cpu.cpp','-o',ob/'cpu'],check=True)
    sp.run(common+['-fobjc-arc','-framework','Foundation','-framework','Metal',ob/'device.mm','-o',ob/'device'],check=True)
def admit():
    for mode in range(5):
        folder=ob/str(mode);folder.mkdir(exist_ok=True)
        with (rr/f'cpu-{mode}.csv').open('w') as o,(rr/f'cpu-{mode}.log').open('w') as e:
            sp.run([ob/'cpu',dest/(focus+'.ops'),dest/(focus+'.slots'),str(mode),'256',folder],stdout=o,stderr=e,check=True)
        image,ref,stats=expected(mode)
        print(mode,stats)
        assert image==(folder/'ref-294.bin').read_bytes()
        other=(folder/'ref.bin').read_bytes()
        assert ref==other,(ref[:64].hex(),other[:64].hex())
if __name__=='__main__' and 'host' in sys.argv:hosts();admit()
sys.path.insert(0,str(root/'air/scripts'))
from passes import optimize,pack
def code(stage):
    return (file(focus,'-typed.original.ll') if stage=='msc' else direct/(focus+'-rt-final.ll')).read_text()
def modify(stage,src,kind):
    msc=stage=='msc'
    if msc:
        values=['%1956','%1958','%1939','%1961']
        group,tid='%2','%1'
        heap='  %ob.heap = bitcast %struct.res_desc_heap_ab addrspace(2)* %7 to i8 addrspace(2)*\n'
        marker='  %1961 = call i32 @air.simd_shuffle.u.i32(i32 %1939, i16 %1960)'
        heapname='%ob.heap'
    else:
        values=['%v1718','%v1721.ctz','%v1677','%v1722']
        group,tid='%group','%tid'
        heap='';heapname='%heap'
        marker='  %v1722 = call i32 @air.simd_shuffle.u.i32(i32 %v1677, i16 %v1722.lane)'
    assert src.count(marker)==1
    if kind=='plain':return src
    assert kind=='trace'
    data=heap+f'''  %ob.rec = getelementptr i8, i8 addrspace(2)* {heapname}, i64 7440
  %ob.ptr = bitcast i8 addrspace(2)* %ob.rec to i32 addrspace(1)* addrspace(2)*
  %ob.data = load i32 addrspace(1)*, i32 addrspace(1)* addrspace(2)* %ob.ptr, align 8
  %ob.g = extractelement <3 x i32> {group}, i32 0
  %ob.b = shl i32 %ob.g, 5
  %ob.t = add i32 %ob.b, {tid}
  %ob.off = shl i32 %ob.t, 2
  %ob.p = getelementptr i32, i32 addrspace(1)* %ob.data, i32 %ob.off'''
    for i,value in enumerate(values):
        data+=f'''
  %ob.x{i} = getelementptr i32, i32 addrspace(1)* %ob.p, i32 {i}
  store i32 {value}, i32 addrspace(1)* %ob.x{i}, align 4'''
    return src.replace(marker,marker+'\n'+data)
def emit(stage,text,folder):
    raw=paths[stage].read_bytes()
    if stage=='msc':result,_=optimize(raw,'verify',text)
    else:
        b=sp.check_output(['metal-as','-','-o','-'],input=text.encode())
        if b[:4]==bytes.fromhex('dec0170b'):b=b[20:20+struct.unpack_from('<I',b,12)[0]]
        result=pack(raw,b)
    folder.with_suffix('.ll').write_text(text)
    folder.with_suffix('.metallib').write_bytes(result)
def prepare():
    for stage in stages:
        p=code(stage)
        for kind in ['plain','trace']:
            emit(stage,modify(stage,p,kind),ob/(stage+'-'+kind))
def cases():
    for stage in stages:
        yield stage,'original',paths[stage]
        for label in ['plain','trace']:
            yield stage,label,ob/(stage+'-'+label+'.metallib')
def execute(tag,mode,jobs,reps=1):
    assert (ob/str(mode)/'ref.bin').read_bytes()==expected(mode)[1]
    run=rr/tag;run.mkdir()
    args=[ob/'device',run,dest/(focus+'.slots'),str(mode),'256',str(reps)]
    for j,(stage,kind,path) in enumerate(jobs):
        f=run/(stage+'-'+kind+'.metallib')
        shutil.copyfile(path,f);args.append(f)
    (run/'run.json').write_text(json.dumps(dict(mode=mode,jobs=[(x,y,sha(p)) for x,y,p in jobs],
                  host=sha(ob/'device'),argv=list(map(str,args)),reps=reps)))
    with (run/'device.csv').open('w') as o,(run/'device.log').open('w') as e:
        sp.run(args,stdout=o,stderr=e,check=True,timeout=120)
    with (run/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in args[6:]]],check=True,stdout=log,stderr=log)
def audit(tag):
    run=rr/tag;info=json.loads((run/'run.json').read_text())
    im,ref,stats=expected(info['mode'])
    assert len(list(csv.DictReader((run/'device.csv').open())))==len(info['jobs'])*(1+info['reps'])
    result=[]
    for j,(stage,kind,hashval) in enumerate(info['jobs']):
        lib=run/(stage+'-'+kind+'.metallib')
        assert sha(lib)==hashval
        native=Path(str(lib)+'.archive.bin')
        archived=Path(str(paths[stage])+'.archive.bin')
        diff=native.read_bytes()!=archived.read_bytes()
        if kind in ['original','plain']:assert not diff
        assert (run/f'gpu-{j}-294.bin').read_bytes()==im
        v=(run/f'trace-{j}.bin').read_bytes()
        assert len(v)==len(ref)
        exp=ref if kind=='trace' else b'\xba'*len(v)
        counts=[sum(l!=m for l,m in zip(memoryview(v).cast('I')[i::4],memoryview(exp).cast('I')[i::4])) for i in range(4)]
        print(tag,stage,kind,*counts,flush=True)
        result.append([tag,stage,kind,stats['active'],stats['nonzero'],*counts,sha(native)])
    with (run/'results.csv').open('w') as f:
        w=csv.writer(f);w.writerow('tag stage test active nonzero ballot index source shuffle native'.split());w.writerows(result)
    return result
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare()
    if sys.argv[1]=='run':
        for mode in map(int,sys.argv[2:]):
            tag='mask-'+str(mode);execute(tag,mode,list(cases()));audit(tag)
    if sys.argv[1]=='audit':
        for tag in sys.argv[2:]:audit(tag)
