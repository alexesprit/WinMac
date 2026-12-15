"""Check dynamic accesses, ownership and coverage before a device replay."""
from family_model import *
shape_cols='sampler extra store0 begin0 end0 store1 begin1 cutoff'.split()
def layout(h):
    row,=[x for x in read(rm/'shapes.csv') if x['hash']==h]
    assert row['layout']==sha(fm/(h+'.slots')) and row['ops']==sha(fm/(h+'.ops'))
    values=[int(row[x]) for x in shape_cols]
    p=Program(h)
    if values[1]:
        head,=[k for k,q in p.d.items() if q[2:3]==['dx.op.waveReadLaneFirst.i32'] and p.at[k]=='b0']
        assert p.d[p.d[head][-1]][2]=='dx.op.flattenedThreadIdInGroup.i32'
        use,=[q for q in p.d.values() if head in q]
        assert use[:4]==['i32','bin','And',head] and p.lit(use[-1])==-32
    return values
def wide():
    return replace(data(),'if(slot==74)im.w=im.h=im.d=64;','if(slot==74){im.w=im.h=64;im.d=198;}')
def data():
    s=(root/'rt/src/whole_data.hpp').read_text()
    s=replace(s,'unsigned variant;',r'''unsigned variant;
    U compare=0,mask=0;
    std::vector<V> extra;''')
    s=replace(s,'        FILE *f=',r'''        compare=strtoul(getenv("STUDY_COMPARE"),nullptr,0);
        mask=strtoul(getenv("STUDY_MASK"),nullptr,0);
        assert(compare==6 || compare==7);
        FILE *f=''')
    s=replace(s,'            if(slot==273)',r'''            if(slot==21){
                assert(kind==10);
                extra.resize(4096);
                continue;
            }
            if(slot==273)''')
    s=replace(s,'            if(slot==277){im.w=',r'''            if(slot==70)im.w=im.h=64;
            if(slot==74)im.w=im.h=im.d=64;
            if(slot==277){im.w=''')
    s=replace(s,'                // The 3',r'''                if(slot==74)p={mask,0,0,0};
                // The 3''')
    s=replace(s,'tex.size()==40','tex.size()==(compare==7?40:38)+(extra.empty()?0:2)')
    s=replace(s,'buf[999][273]=0x80000000u;','buf[999][273]=buf[999][21]=0x80000000u;')
    return '#include <cstdlib>\n'+s
def interpreter():
    s=(root/'rt/src/whole_cpu.cpp').read_text()
    s=s.replace('20000','24000').replace('table[70]','table[96],ntable').replace('d[10]','d[14]')
    s=replace(s,'blockCount==232','blockCount>=176 && blockCount<=263')
    s=replace(s,'    read(blocks,blockCount);','    read(&ntable,1);assert(ntable<=96);read(blocks,blockCount);')
    s=replace(s,'read(table,70)','read(table,ntable)')
    s=s.replace('>=70','>=ntable').replace('assert(a<70);','assert(a<ntable);')
    s=replace(s,'block==223','block==blockCount-9')
    s=replace(s,'case 36:return x<y;', 'case 35:return x>=y;case 36:return x<y;')
    s=replace(s,'static U bad=0,',r'''static U event[6],active,red,additional,load116,max116,highest74;
static U bad=0,''')
    s=replace(s,'        case OP_buffer:',r'''        case OP_lane:out=lane;break;
        case OP_reduceOr:{
            U combined=0;
            for(U m=active;m;m&=m-1)combined|=U(regs[d[0]][__builtin_ctz(m)]);
            out=combined;++red;break;
        }
        case OP_half:{
            uint16_t h=a;_Float16 u;memcpy(&u,&h,2);out=word(float(u));break;
        }
        case OP_udiv:if(!b){issue("divide-zero");b=1;}out=a/b;break;
        case OP_urem:if(!b){issue("remainder-zero");b=1;}out=a%b;break;
        case OP_utof:out=word(float(a));break;
        case OP_buffer:
            if(d[2]==21){
                ++additional;
                if(!d[1])issue("extra-type");
                if(a>=in.extra.size()){issue("extra-range",a);v={};break;}
                v=in.extra.at(a);break;
            }
            assert(d[2]==273);''')
    s=replace(s,'issue("class-range",a);','{issue("class-range",a);v={};break;}')
    s=replace(s,'assert(b%4==0 && W(b)/4+d[2]<=r.size());',r'''if(b%4 || W(b)/4+d[2]>r.size()){
                issue("raw-range",d[0],b,d[2]);v={};break;
            }
            if(d[0]==116){++load116;max116=std::max(max116,b+4*d[2]);}''')
    s=replace(s,'            ++accesses[idx];','            if(idx==74)highest74=std::max(highest74,wordAt(3));\n            ++accesses[idx];')
    s=replace(s,'                ++perSlot[idx];',r'''                ++perSlot[idx];
                if(idx==283) {
                    const bool last=k==event[3];
                    assert(last || k==event[0]);
                    U lo=regs[event[last?4:1]][lane],hi=last?68:U(regs[event[2]][lane]);
                    S cut=last?S(regs[event[5]][lane]):S(hi-1);
                    U at=wordAt(3);
                    if(lo>=hi || hi>68 || at<lo || at>=hi)issue("range",lo,hi,at);
                    if(wordAt(7)!=word(float(S(at)<=cut)))issue("alpha",wordAt(7),at,cut);
                    if(at==lo)printf("%u,%u,%u,%u,%u,%u,%u,%d\n",grp,lane,b,wordAt(2),last,lo,hi,cut);
                }''')
    s=replace(s,'lane=__builtin_ctz(m);step(in,first);','lane=__builtin_ctz(m);active=mask;step(in,first);')
    s=replace(s,'    // Host-only adverse',r'''    assert(argc==16);
    for(U i=0;i<6;i++){event[i]=atoi(argv[10+i]);assert(event[i]<23000);}
    in.buf.at(24)[576/4]=word(strtof(argv[7],nullptr));
    in.buf.at(24)[592/4]=word(strtof(argv[8],nullptr));
    in.buf.at(24)[596/4]=word(strtof(argv[9],nullptr));
    printf("group,lane,x,y,phase,start,end,cut\n");
    // Host-only adverse''')
    i=s.index('    printf("block,');j=s.index('    if(bad)return',i)
    s=s[:i]+r'''    for(U i=0;i<blockCount;i++){
        if(hits[i])++visited;
        most=std::max(most,maxhits[i]);
        if(hits[i])fprintf(stderr," b%u=%u:%u",i,hits[i],maxhits[i]);
    }
    fprintf(stderr,"\n");
    for(auto [idx,t]:accesses)fprintf(stderr," %u/%u/%u",idx,t,perSlot[idx]);
    fprintf(stderr,"\ngroups=%u steps=%u blocks=%u total=%u maxvisits=%u bad=%u nonuniform=%u writes=%u reductions=%u extra=%u loads116=%u end116=%u layer74=%u\n",
        grp,invocations,visited,blockCount,most,bad,nondistinct,perSlot[283],red,additional,load116,max116,highest74);
    assert(perSlot[283]==perSlot[284]);
'''+s[j:]
    return s
def checked():
    s=replace(interpreter(),'#include "whole_data.hpp"','#include "wide.hpp"')
    s=replace(s,'case OP_first:out=regs[d[0]][first];if(out!=a)nondistinct++;break;',r'''case OP_first:
            out=regs[d[0]][first];
            if(ip<blocks[1]){
                assert(active==~0u && first==0 && out==0 && a==lane);
            } else if(out!=a)nondistinct++;
            break;''')
    return s
def build(mode,pilot=False):
    source=fm/('host.cpp' if pilot else 'full.cpp')
    header=fm/('whole_data.hpp' if pilot else 'wide.hpp')
    pre,main=(data(),interpreter()) if pilot else (wide(),checked())
    exe=fm/('check' if pilot else 'walk')
    if mode=='build':
        source.write_text(main);header.write_text(pre)
        sp.run(['xcrun','clang++','-ffp-contract=off','-std=c++17','-O3',source,'-o',exe],check=True)
    assert source.read_text()==main and header.read_text()==pre
def casekey(h,case,mask,n):return f'{h[:4]}-{case}-{mask:x}-{n}'
def observe(h,case,mask,n,mode,save=True,pilot=False):
    m,d,s,b=allcases[case]
    assert d>0 and s*math.log2(1+b)<=1 and min(s,b)>=0
    cmp,extra,*ids=layout(h)
    assert not mask or extra
    name=('' if pilot else 'wide-')+casekey(h,case,mask,n);tag=rm/name;dest=fm/name
    exe=fm/('check' if pilot else 'walk')
    cmd=list(map(str,[exe,fm/(h+'.ops'),fm/(h+'.slots'),m,n,dest if save else '-',0,d,s,b,*ids]))
    env=dict(STUDY_COMPARE=str(cmp),STUDY_MASK=str(mask))
    if mode=='run' and not tag.exists():
        tag.mkdir();dest.mkdir()
        sources=[exe,fm/('host.cpp' if pilot else 'full.cpp'),fm/('whole_data.hpp' if pilot else 'wide.hpp'),fm/'ops.h',fm/(h+'.ops'),fm/(h+'.slots')]
        with (tag/'events.csv').open('w') as f,(tag/'cpu.log').open('w') as e:
            z=sp.run(cmd,env=dict(os.environ,**env),stdout=f,stderr=e,timeout=120)
        (tag/'meta.json').write_text(json.dumps(dict(cmd=cmd,env=env,code=z.returncode,sha={p.name:sha(p) for p in sources}),indent=2))
    meta=json.loads((tag/'meta.json').read_text())
    assert (meta['cmd'],meta['env'])==(cmd,env) and all(sha(fm/k)==v for k,v in meta['sha'].items())
    log=(tag/'cpu.log').read_text()
    if meta['code']!=0 or 'bad=0 nonuniform=0' not in log:
        print(name,'reject',meta['code'],log[:90],log.splitlines()[-1][-220:],flush=True)
        return None
    info={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',log.splitlines()[-1])}
    table=defaultdict(list);owners={}
    for row in read(tag/'events.csv'):
        j,l,x,y,phase,lo,hi,cut=map(int,row.values())
        assert j<n and 0<=lo<hi<=68 and x<85 and y<42
        assert (j%32*8+l%8,j//32*4+l//8)==(3*x+2,3*y+2)
        assert owners.setdefault((x,y),(j,l))==(j,l)
        table[x,y].append((phase,lo,hi,cut))
    assert info['groups']==n and info['writes']==68*len(owners)
    for records in table.values():
        assert [z for _,lo,hi,_ in records for z in range(lo,hi)]==list(range(68))
        assert all(not p for p,_,_,_ in records[:-1])
    if save:assert len(list(dest.glob('ref-*.bin')))==10
    print(name,len(owners),info['blocks'],info['reductions'],info['extra'],info['end116'],info['layer74'],flush=True)
    return table,info
if __name__=='__main__':
    if sys.argv[1]=='build':build('build');build('build',True)
    else:
        pilot=sys.argv[1].endswith('-pilot')
        build('audit',pilot)
        for h in family:
            for case in sys.argv[4:]:observe(h,case,0,int(sys.argv[2]),sys.argv[1].split('-')[0],bool(int(sys.argv[3])),pilot)
