"""Follow a numerical discrepancy at a selected tile. Keep main outputs in place.
Probe writes are in an independent 320th descriptor. One group only.
"""
from whole_device import *
probes=[(2,133,127),(3,52,55),(4,44,68),(5,0,113)]
def pilot_values(p):
    tests={branch[1] for b,branch in p.br.items() if branch[0]=='cond'}
    values='2216 2217 2221 2244 2266 14850 14851 2109 2111 2112 2115 2116 1282 700 15147 15148 15151 15152 15381 15360 15409 15412 15416 15420 15424 15427 15430 16095 16096 16097 16098 16099 16100 16101 16114 16115 16116 16579 16592 16595 16602 16603 16706 16707 16714 16715 16721 16722 16769 16777 16878 16906 16947 16949 16953 16958 16961 16971 16974 17079 17082 17085 17110 17113 17116 17142 17230 17240 17252 17255 17322'.split()
    return tests|{'v'+x for x in values if 'v'+x in p.d}
def instrument(raw,p,watch):
    assert not watch or max(int(k[1:]) for k in watch)<18000
    got=set();lines=[];phis=[]
    def store(k,ty):
        assert k not in got and ty in ('float','i1','i32')
        got.add(k)
        x='%'+k;dest='%tr.'+k
        if ty!='i32':
            cmd='bitcast float' if ty=='float' else 'zext i1'
            lines.append(f'  {dest}.bits = {cmd} {x} to i32');x=dest+'.bits'
        lines.append(f'  {dest} = getelementptr i32, i32 addrspace(1)* %trace.start, i32 {32*int(k[1:])}')
        lines.append(f'  store i32 {x}, i32 addrspace(1)* {dest}, align 4')
    for line in raw.splitlines():
        if ' = phi ' not in line and phis:
            for key in phis:store(key,p.d[key][0])
            phis=[]
        lines.append(line)
        if line=='b0:':
            lines.extend('''  %trace.entry = getelementptr i8, i8 addrspace(2)* %heap, i32 7656
  %trace.addr = bitcast i8 addrspace(2)* %trace.entry to i32 addrspace(1)* addrspace(2)*
  %trace.base = load i32 addrspace(1)*, i32 addrspace(1)* addrspace(2)* %trace.addr, align 8
  %trace.start = getelementptr i32, i32 addrspace(1)* %trace.base, i32 %tid'''.splitlines())
        if (m:=re.match(r'^  %(v[0-9]+) = ',line)) and m[1] in watch:
            if ' = phi ' in line:phis.append(m[1])
            else:store(m[1],p.d[m[1]][0])
    assert watch==got,watch-got
    return '\n'.join(lines)+'\n'
def probe(tag,keys=None,override=None):
    # Use the same cleanup as direct/scripts/rt_air.py.
    from rt_air import llvm,library
    p=Program()
    raw=(direct/(g+'-rt.ll')).read_text()
    watch=keys if keys!=None else pilot_values(p)
    code=override(raw,p) if override else instrument(raw,p,watch) if watch else raw
    (a/(tag+'.ll')).write_text(code)
    with llvm.create_context() as ctx:
        with llvm.parse_assembly(code,context=ctx) as mod:
            mod.verify()
            pm=llvm.create_module_pass_manager()
            pm.add_instruction_combining_pass();pm.add_cfg_simplification_pass();pm.add_gvn_pass();pm.add_dead_code_elimination_pass()
            pm.run(mod);mod.verify()
            (a/(tag+'-final.ll')).write_text(str(mod))
            blob=library(mod.as_bitcode(),b'main')
    (a/(tag+'.metallib')).write_bytes(blob)
    (r/(tag+'-keys.json')).write_text(json.dumps(sorted(watch,key=lambda k:int(k[1:]))))
    print(tag,len(watch),len(blob))
    if not watch:assert blob==lib(g,'direct').read_bytes()
def host_trace():
    code=(root/'rt/src/whole_device.mm').read_text().replace('    auto dev=MTLCreateSystemDefaultDevice();','''    assert(groups==1 && count==1 && reps==0);
    U tile=atoi(getenv("STUDY_TILE"));assert(tile<1024);
    in.classes[0]=in.classes.at(tile);
    auto dev=MTLCreateSystemDefaultDevice();''')
    code=code.replace('    auto heap=[dev newBuffer', '''    auto tr=[dev newBufferWithLength:18000*32*4 options:0];
    memset(tr.contents,0xba,tr.length);
    h[319]={tr.gpuAddress,0,tr.length};
    auto heap=[dev newBuffer''')
    code=code.replace('        [e dispatchThreadgroups:', '''        [e useResource:tr usage:MTLResourceUsageWrite];
        [e dispatchThreadgroups:''')
    code=code.replace('        check(samplers.count==8,', '''        auto dump=[NSData dataWithBytes:tr.contents length:tr.length];
        check([dump writeToFile:[dest stringByAppendingPathComponent:@"observed.bin"] atomically:YES],@"write");
        check(samplers.count==8,''')
    (a/'probe.mm').write_text(code)
    source=(root/'rt/src/whole_cpu.cpp').read_text().replace('    // Host-only adverse','''    in.classes[0]=in.classes.at(atoi(getenv("STUDY_TILE")));
    // Host-only adverse''')
    source=source.replace('    if(bad)return 2;', '''    if(bad)return 2;
    FILE *trace=fopen((std::string(argv[5])+"/host.bin").c_str(),"wb");assert(trace);
    for(U i=0;i<18000;i++)for(U j=0;j<32;j++){
        U x=regs[i][j];assert(fwrite(&x,4,1,trace)==1);
    }
    fclose(trace);''')
    (a/'probe.cpp').write_text(source)
    for suffix,exe,extra in [('.cpp','probe_cpu',['-ffp-contract=off']),('.mm','probe_gpu',['-fobjc-arc','-framework','Foundation','-framework','Metal'])]:
        sp.run(['xcrun','clang++','-std=c++17','-O2','-I',root/'rt/src',*extra,a/('probe'+suffix),'-o',a/exe],check=True)
def run_trace(tag,cpu="probe_cpu"):
    import os
    parent=r/tag;parent.mkdir(exist_ok=True)
    for m,x,y in probes:
        path=parent/str(m)
        if path.exists():continue
        path.mkdir()
        tile=x//8+32*(y//4);env=dict(os.environ,STUDY_TILE=str(tile))
        slots=a/(g+'.slots');b=path/(tag+'.metallib')
        shutil.copy2(a/b.name,b)
        commands=[[a/cpu,a/(g+'.ops'),slots,str(m),'1',path],[a/'probe_gpu',path,slots,str(m),'1','0',b],
                  [root/'agx/scripts/extract',str(b)+'.archive']]
        with (path/'log').open('w') as log:
            for cmd in commands:sp.run(cmd,env=env,stdout=log,stderr=log,timeout=70,check=True)
        print(tag,m,x,y,tile,flush=True)
def bits(q):return struct.unpack('<f',struct.pack('<I',q))[0]
def trace_result(tag):
    p=Program()
    keys=json.loads((r/(tag+'-keys.json')).read_text())
    with (r/(tag+'-trace.csv')).open('w') as out:
        w=csv.writer(out);w.writerow('mode key lane cpu gpu fcpu fgpu'.split())
        for mode,x,y in probes:
            path=r/tag/str(mode)
            host,device=(memoryview((path/f).read_bytes()).cast('I') for f in ('host.bin','observed.bin'))
            def region(blob):
                return b''.join(blob[16*(j*256+(x&~7)):16*(j*256+(x&~7)+8)] for j in range(y&~3,(y&~3)+4))
            n='active-776d-'+str(mode)
            for suffix,src in [('ref-287.bin',a/n),('gpu-0-287.bin',r/n)]:
                left=region((path/suffix).read_bytes());right=region((src/suffix).read_bytes())
                assert len(left)==512 and left==right,(tag,mode,suffix,'probe changes outputs')
            lane=8*(y%4)+x%8;diff=[]
            for k in keys:
                i=32*int(k[1:])+lane
                l,z=host[i],device[i]
                if z==0xbabababa:continue
                w.writerow([mode,k,lane,l,z,bits(l),bits(z)])
                if z!=l:diff.append(k)
            print(mode,x,y,len(diff),diff[:15])
if __name__=='__main__':
    if 'host' in sys.argv:host_trace()
    if 'build' in sys.argv:probe('trace0',set());probe('trace1')
    if 'run' in sys.argv:run_trace(sys.argv[-1])
    if 'audit' in sys.argv:trace_result(sys.argv[-1])
