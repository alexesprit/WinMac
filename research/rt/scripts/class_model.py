"""Specialize whole_code + whole_cpu for the 24-block list producer.
Check host bounds, counter locations and per-class key uniqueness before dispatch.
"""
from class_compile import *
from family_model import replace
import inspect,whole_code
ca=cg/'producer';cm=cr/'producer';src=root/'rt/src'
for d in (ca,cm):d.mkdir(exist_ok=True)
cases={
    'unit':(1,1,0,18,0),'odd':(31,17,1,31,1),
    'scatter':(32,32,1,31,1),'areas':(32,32,2,31,1),'mix':(32,32,3,31,1),
    'bands':(32,32,4,31,1),'pair':(32,32,5,31,0),
    **{f'only{i}':(32,32,0,i,0) for i in (0,1,2,16,17,18,19,31)}
}
def encode():
    ops=whole_code.ops+'urem udiv wmax wor flat atomic put'.split()
    s=inspect.getsource(whole_code.make)
    s=replace(s,"gvalues=p.lit(p.d['g0'][-1]);assert len(gvalues)==70","gvalues=[0]*70")
    s=replace(s,"assert p.lit(z[0])==0;emit('group')","assert p.lit(z[0]) in (0,1);emit('group',p.lit(z[0]))")
    s=replace(s,"if offset[0]=='v':assert slot==999 and off==4*273","if slot==999:assert off in (4*272,4*279,4*280)")
    s=replace(s,"assert idx(z[0])==273","assert idx(z[0])==272")
    s=replace(s,"elif name=='waveReadLaneFirst':",'''elif name in ('flattenedThreadIdInGroup','waveGetLaneIndex'):
                    assert not z
                    emit('flat')
                elif name=='waveActiveBit':
                    assert p.lit(z[1])==1
                    emit('wor',operand(z[0]))
                elif name=='waveActiveOp':
                    assert p.lit(z[1])==3 and p.lit(z[2])==0
                    emit('wmax',operand(z[0]))
                elif name=='atomicBinOp':
                    assert idx(z[0]) in (281,278) and p.lit(z[1])==0 and p.lit(z[5])==1
                    assert p.lit(z[3])==p.lit(z[4])==None
                    emit('atomic',idx(z[0]),operand(z[2]))
                elif name=='bufferStore':
                    assert idx(z[0]) in (279,280) and p.lit(z[2])==None and p.lit(z[-1])==15
                    emit('put',idx(z[0]),operand(z[1]),operand(z[3]),int(args[0].endswith('.i32')))
                elif name=='waveReadLaneFirst':''')
    s=replace(s,"assert len(desc)==52 and list(sorted(i for i,x in desc.items() if x>=4096))==list(range(281,291))",
         """assert set(desc)=={24,25,62,101,107,111,115,116,117,*range(272,283)}
    assert {i for i,t in desc.items() if t>=4096}=={278,279,280,281}""")
    ns=dict(vars(whole_code),a=ca,r=cm,ops=ops)
    exec(compile(s,'class-encoder','exec'),ns)
    ns['make'](load(classify))
    (ca/'ops.h').write_text('enum OP { '+', '.join('OP_'+k for k in ops)+' };\n')
def cpp():
    s=(src/'whole_cpu.cpp').read_text().split('int main(')[0].replace('Inputs &in','ClassInputs &in')
    s=replace(s,'#include "whole_data.hpp"','#include "class_inputs.hpp"\nstatic ClassOutput *outbuf;')
    s=replace(s,'case 36:return x<y;', 'case 35:return x>=y;case 36:return x<y;')
    s=replace(s,'blockCount==232','blockCount==24')
    s=replace(s,'case OP_group:out=grp;break;',r'''case OP_group:out=d[0]?grp/in.width:grp%in.width;break;
        case OP_flat:out=lane;break;
        case OP_urem:assert(b);out=a%b;break;
        case OP_udiv:assert(b);out=a/b;break;
        case OP_wor:out=0;for(U n=0;n<32;n++)out|=regs[d[0]][n];break;
        case OP_wmax:{
            float result=-INFINITY;
            for(U n=0;n<32;n++){
                float value=number(U(regs[d[0]][n]));assert(std::isfinite(value));
                result=std::fmax(result,value);
            }
            out=word(result);break;
        }
        case OP_atomic:{
            assert(!lane && b%32==0 && b/32<32);
            out=outbuf->buf.at(d[0]).at(b/4)++;
            assert(out<in.width*in.height);break;
        }
        case OP_put:{
            assert(!lane && d[3]==1);
            U &dest=outbuf->buf.at(d[0]).at(b);
            assert(dest==0xfeedfad5u);
            dest=wordAt(2);
            assert((dest&65535)==(grp%in.width)+256*(grp/in.width));
            if(d[0]==280)assert(b/(in.width*in.height)==in.groupClass(grp%in.width,grp/in.width));
            break;
        }''')
    s=replace(s,'if(a>=in.classes.size())','assert(a==0);if(a>=in.classes.size())')
    s=replace(s,'case OP_fd:out=word(f/g);','case OP_fd:assert(g!=0.f);out=word(f/g);')
    s=replace(s,'if(ops[ip].op==OP_phi)continue;', '''if(ops[ip].op==OP_phi)continue;
            if(ops[ip].op==OP_wmax || ops[ip].op==OP_wor)assert(mask==~0u);''')
    return s+r'''
int main(int argc,char **argv){
    assert(argc==8 || argc==9);
    readprogram(argv[1]);
    ClassInputs in(atoi(argv[3]),atoi(argv[4]),atoi(argv[5]),atoi(argv[6]),atoi(argv[7]));
    U n=in.width*in.height;
    ClassOutput output(n);outbuf=&output;
    for(grp=0;grp<n;grp++)assert(!run(in,argc==9?atoi(argv[8]):0));
    for(auto slot:{281,278}){
        U total=0;
        for(auto num:output.buf[slot])total+=num;
        assert(total==((slot==281||atoi(argv[7]))?n:0));
        fprintf(stderr,"%u/%u ",slot,total);
    }
    fprintf(stderr,"invocations=%u issues=%u first_diff=%u\n",invocations,bad,nondistinct);
    if(bad)return 2;
    output.write(argv[2]);
}
'''
def build():
    encode()
    source=ca/'host.cpp';source.write_text(cpp())
    sp.run(['xcrun','clang++','-std=c++17','-O2','-ffp-contract=off','-I',src,source,'-o',ca/'host'],check=True)
def invoke(tag,watch=None):
    cmd=[ca/'host',ca/(classify+'.ops'),ca/tag,*map(str,cases[tag])]
    if watch:cmd.append(str(watch))
    return cmd
def record(stem,n):
    files=[Path(str(stem)+f'-{i}.bin') for i in (281,280,278,279)]
    assert [f.stat().st_size for f in files]==[1024,n*128]*2
    return list(map(sha,files))
def trial(mode):
    report=[]
    for tag,args in cases.items():
        log=cm/(tag+'.log')
        if mode=='run' and not (ca/(tag+'-279.bin')).exists():
            with log.open('w') as f:sp.run(invoke(tag),stderr=f,stdout=f,check=True)
        assert 'issues=0 ' in log.read_text()
        assert cpp()==(ca/'host.cpp').read_text()
        report.append([tag,*args,sha(log),*record(ca/tag,args[0]*args[1])])
    store_table(cm/'host.csv','tag width height pattern enable second log counts0 keys0 counts1 keys1',report,mode)
    print('cases',len(report),'groups',sum(q[1]*q[2] for q in report))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:trial(arg)
