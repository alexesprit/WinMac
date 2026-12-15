"""Derive a checked CPU walker from the Gather interpreter, without changing it."""
from resolve_code import *
rt=root/'rt/src'
def build():
    common=(rt/'whole_data.hpp').read_text().split('struct Inputs {')[0]+'}\n'
    (dest/'resolve_types.hpp').write_text(common)
    s=(rt/'whole_cpu.cpp').read_text()
    s=s.replace('whole_data.hpp','resolve_inputs.hpp').replace('[1024]','[2048]').replace('20000','104096')
    s=s.replace('blockCount==232','blockCount==1373').replace('d[10]','d[18]')
    s=s.replace('case 32:return x==y;', '''case 10:return !(a<=b);case 14:return !(a==b);
        case 35:return x>=y;
        case 32:return x==y;''')
    s=s.replace('case 27:return std::floor(a);','''case 12:return std::cos(a);case 13:return std::sin(a);case 29:return std::trunc(a);
        case 27:return std::floor(a);''')
    s=s.replace('static void step(Inputs &in,U first){','''static std::map<U,U> high,low;
static void logread(U id,U off,U n){
    high[id]=std::max(high[id],off+n);++accesses[id];
    if(!low.count(id) || low[id]>off)low[id]=off;
}
static void step(Inputs &in,U first,U mask){''').replace('step(in,first);','step(in,first,mask);')
    i=s.index('        case OP_group:');j=s.index('        case OP_store:',i)
    s=s[:i]+'''        case OP_group: assert(d[0]<2);out=d[0]?0:grp;break;
        case OP_lane: out=lane;break;
        case OP_first32: out=regs[d[0]][first];break;
        case OP_rem:assert(b);out=a%b;break;
        case OP_ballot:{
            U result=0;
            for(U h=mask;h;h&=h-1)if(regs[d[0]][__builtin_ctz(h)])result|=h&-h;
            v={result,0,0,0};break;
        }
        case OP_at:
            assert(b<32 && (mask>>b&1));out=regs[d[0]][b];break;
        case OP_half:{
            uint16_t h=a;_Float16 v16;memcpy(&v16,&h,2);
            out=word(float(v16));break;
        }
        case OP_buffer:{
            auto &z=in.views.at(d[0]);
            if(b>=z.size() || !d[2]){issue("typed-view",d[0],b,d[2]);v={};break;}
            v={z[b],0,0,1};logread(d[0],4*b,4);break;
        }
        case OP_struct:case OP_raw:{
            auto &r=in.buf.at(d[0]);
            W off=ins.op==OP_raw?b:W(b)*d[3]+d[4];
            if(ins.op==OP_struct && d[4]+4*d[2]>d[3])issue("stride",d[3],d[4],d[2]);
            if(off%4 || off/4+d[2]>r.size()){issue("raw-bounds",d[0],b,U(off));v={};break;}
            v={};for(U i=0;i<d[2];i++)v[i]=r.at(off/4+i);
            logread(d[0],U(off),4*d[2]);break;
        }
'''+s[j:]
    s=s.replace('|| block==223','|| ops[blocks[block]].op==OP_trap')
    s=s.replace('fprintf(stderr,"v%u','fprintf(stderr,"v%u')
    s=s.replace('if(!grp && !lane && watch && ops[ip].k==watch)', '''if(!grp && !lane && (watch==ops[ip].k || (watch==99999 && ops[ip].k<100000)))''')
    s=s.replace('watch,U(regs[watch][lane]),number(regs[watch][lane])','ops[ip].k,U(regs[ops[ip].k][lane]),number(regs[ops[ip].k][lane])')
    i=s.index('    // Host-only');j=s.index('    for(auto &[i,t]:in.tex)if(t.kind>=4096)owner',i)
    s=s[:i]+s[j:]
    s=s.replace('n<=in.classes.size()','n<=256').replace('/232','/1373')
    s=s.replace('for(auto [idx,t]:accesses)fprintf(stderr," %u/%u/%u",idx,t,perSlot[idx]);','''for(auto [idx,t]:accesses)
        fprintf(stderr," %u/%u/%u/%u/%u",idx,t,perSlot[idx],low[idx],high[idx]);''')
    code=dest/'resolve_cpu.cpp';code.write_text(s)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',rt,'-I',dest,code,'-o',dest/'cpu'],check=True)
def cpu(tag,mode=0,n=1,watch=0,save=False):
    f=dest/tag
    if save:f.mkdir(exist_ok=True)
    cmd=[dest/'cpu',dest/(focus+'.ops'),dest/(focus+'.slots'),str(mode),str(n),f if save else '-',str(watch)]
    z=sp.run(cmd,capture_output=True,text=True,timeout=60)
    (out/(tag+'.csv')).write_text(z.stdout)
    (out/(tag+'.txt')).write_text(' '.join(map(str,cmd))+'\n'+str(z.returncode)+'\n'+z.stderr)
    print(z.returncode,z.stderr[-440:])
    return z
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:cpu(sys.argv[1],*map(int,sys.argv[2:]))
