"""Checked dynamic-address host walk only. Never initiates Metal execution."""
from deep_code import *
import os
rt=root/'rt/src'
def build():
    s=(dest/'resolve_cpu.cpp').read_text().replace('resolve_inputs.hpp','deep_inputs.hpp')
    s=s.replace('case 10:return', 'case 11:return !(a<b);case 37:return x<=y;case 41:return S(x)<=S(y);case 10:return')
    s=s.replace('case 12:return std::cos','case 28:return std::ceil(a);case 12:return std::cos')
    i=s.index('        case OP_buffer:')
    j=s.index('        case OP_first:',i)
    s=s[:i]+(rt/'deep_step.inc').read_text()+s[j:]
    s=s.replace('    switch(ins.op) {','''    U slot=(d[0]>>31)?U(regs[d[0]&0x7fffffffu][lane]):d[0];
    if(!grp && !lane && (d[0]>>31 || ins.op==OP_raw) && getenv("WALK"))
        fprintf(stderr,"read v%u op%u s%u index%u\\n",k,ins.op,slot,b);
    switch(ins.op) {''')
    s=s.replace('maxhits[block]=','''if(!grp && getenv("WALK"))fprintf(stderr,"b%u\\n",block);
        maxhits[block]=''')
    s=s.replace('assert(b<32 && (mask>>b&1));out=regs[d[0]][b];', 'if(b>=32 || !(mask>>b&1)){issue("shuffle",b,mask);exit(8);}out=regs[d[0]][b];')
    s=s.replace('static void step(','''static unsigned exceptions=0,partial=0;
static std::map<U,std::pair<U,U>> descriptors,reductions;
static void step(''')
    s=s.replace('    switch(ins.op) {', """    if(ins.op==OP_cmp && d[2]<16 && (!std::isfinite(f) || !std::isfinite(g))){
        if(!grp && !lane)fprintf(stderr,"nonfinite cmp v%u code%u args %08x %08x\\n",k,d[2],a,b);
        ++exceptions;
    }
    switch(ins.op) {""")
    s=s.replace('        for(ip=blocks[block];ip+1<', '        partial+=mask!=~0u;\n        for(ip=blocks[block];ip+1<')
    s=s.replace('    if(bad)return 2;', '''    fprintf(stderr,"nonfinite_comparisons=%u partial_masks=%u handles=%zu\\n",exceptions,partial,descriptors.size());
    for(auto [k,p]:descriptors)fprintf(stderr,"handle v%u range %u %u\\n",k,p.first,p.second);
    for(auto [k,p]:reductions)fprintf(stderr,"reduction v%u calls %u OR %08x\\n",k,p.first,p.second);
    if(bad)return 2;''')
    (deep/'deep_cpu.cpp').write_text(s)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',rt,'-I',dest,deep/'deep_cpu.cpp','-o',deep/'cpu'],check=True)
def run(tag,mode,n=1,watch=0,save=True,items=()):
    folder=raw/tag;folder.mkdir(exist_ok=True)
    args=[deep/'cpu',deep/(focus+'.ops'),deep/(focus+'.slots'),str(mode),str(n),folder if save else '-',str(watch)]
    config=folder/'input.cfg'
    with config.open('w') as f:
        for q in items:print(*q,file=f)
    z=sp.run(args,capture_output=True,text=True,timeout=90,env=dict(os.environ,WALK='1',DEEP_CFG=str(config)))
    (folder/'cpu.csv').write_text(z.stdout)
    (folder/'cpu.log').write_text(z.stderr)
    (folder/'cpu.json').write_text(json.dumps(dict(args=list(map(str,args)),status=z.returncode,hashes=[sha(Path(x)) for x in args[:3]])))
    print(tag,z.returncode,z.stderr[-370:])
    return z
if __name__=='__main__':
    import os
    if sys.argv[1]=='build':build()
    else:run(sys.argv[1],*map(int,sys.argv[2:]))
