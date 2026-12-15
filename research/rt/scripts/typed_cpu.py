"""Alternate Resolve root mode. Two R32Uint outputs at x*128+y."""
from deep_admit import *
import resolve_code,inspect,deep_cpu,shutil
space=dest/'typed';save=out/'typed'
for d in [space,save]:d.mkdir(exist_ok=True)
outputs=(290,292)
def build():
    text=(deep/'compile.py').read_text()
    text=text.replace("elif name=='bufferStore':emit('blocked',idx(z[0]))","""elif name=='bufferStore':
                    h,x,more,*data,mask=z
                    assert vals[h][2]==4106 and p.lit(more)==None and p.lit(mask)==15 and len(data)==4
                    emit('blocked',idx(h),operand(x),int(args[0].endswith('i32')),*map(operand,data))""")
    (space/'compile.py').write_text(text)
    shutil.copyfile(deep/'ops.h',space/'ops.h')
    new=[q.removeprefix('OP_') for q in (space/'ops.h').read_text().split('{ ')[1].split(' }')[0].split(', ')]
    frame=dict(vars(resolve_code),dest=space,ops=new)
    exec(compile(text,str(space/'compile.py'),'exec'),frame)
    frame['make'](Resolve(focus))
    dat=(rt/'deep_inputs.hpp').read_text().replace('// TUNING','''assert(mode>=1 && mode<=16);
        root[7]=mode;
        for(U slot:{290u,292u}){
            assert(!views.count(slot));
            views[slot].resize(32768,0xa3a3a3a3);
            buf.at(999).at(slot)=0x80000000;
        }''')
    # Keep the same dynamic 302 configuration as the admitted texture path.
    dat=dat.replace('if(mode>=2){','if(mode>=1){')
    dat=dat.replace('        if(const char *path=getenv("DEEP_CFG"))', '''        views.at(278).resize(65536);
        if(const char *path=getenv("DEEP_CFG"))''')
    dat=dat.replace('}else assert(false);','''}else if(op==5){
                    assert(j==278 && off==0 && value<=3 && n==16384);
                    for(U i=0;i<n;i++){
                        U x=i>>7,y=i&127;
                        U depth[]={0x3c00u,0x3800u,0x4000u,0x4400u};
                        views.at(j).at(i*3)=depth[(x^y)&value];
                        views.at(j).at(i*3+2)=0x80000000;
                    }
                }else assert(false);''')
    (space/'typed_inputs.hpp').write_text(dat)
    s=(deep/'deep_cpu.cpp').read_text().replace('deep_inputs.hpp','typed_inputs.hpp')
    s=s.replace('case OP_literal:v={d[0],d[1],d[2],d[3]}','case OP_literal:v={d[0],d[1],d[2],in.root[7]}')
    s=s.replace('case OP_blocked:issue("out-of-scope buffer store",slot);exit(8);','''case OP_blocked:{
            if((slot!=290 && slot!=292) || !d[2] || b>=32768){issue("typed store",slot,b,d[2]);exit(8);}
            U t=1+grp*32+lane;U &last=owner.at(slot).at(b);
            if(last)issue("typed alias",slot,b,last);
            last=t; perSlot[slot]++;
            for(U i=4;i<=6;i++)if(wordAt(i)!=wordAt(3))issue("component",slot,i);
            in.views.at(slot).at(b)=wordAt(3);
            logread(slot,4*b,4);
            break;
        }''')
    s=s.replace('    for(auto &[i,t]:in.tex)if(t.kind>=4096)owner', '''    for(U slot:{290u,292u})owner[slot].resize(32768);
    for(auto &[i,t]:in.tex)if(t.kind>=4096)owner''')
    s=s.replace('    if(strcmp(argv[5],"-")){','''    if(strcmp(argv[5],"-")){
        for(U slot:{290u,292u}){
            std::string name=std::string(argv[5])+"/ref-"+std::to_string(slot)+".bin";
            FILE *out=fopen(name.c_str(),"wb");assert(out);
            assert(fwrite(in.views.at(slot).data(),4,32768,out)==32768);fclose(out);
        }''')
    assert 'in.root[7]' in s and 'typed alias' in s
    (space/'cpu.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,space/'cpu.cpp','-o',space/'cpu'],check=True)
def simulate(name,mode,n=1,watch=99999,items=None,verbose=True):
    if items==None:items=alt()
    fn=deep_cpu.run
    cpu=type(fn)(fn.__code__,dict(fn.__globals__,deep=space,raw=save))
    with redirect_stdout(io.StringIO()):z=cpu(name,mode,n,watch,True,items)
    if verbose:
        msg=' '.join(l for l in z.stderr.splitlines() if l.startswith(('group','nonfinite_','reduction')))
        print(name,z.returncode,msg[:360],flush=True)
    return z
def alt():
    return recipe(1)+[(2,286,0,0xc4000000,1)]
def sweep():
    for mode in [7,8,3,2,1,9]:
        simulate('route-'+str(mode),mode)
if __name__=='__main__':
    for k in sys.argv[1:]:{'build':build,'sweep':sweep}[k]()
