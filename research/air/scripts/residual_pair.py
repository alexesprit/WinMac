"""Producer proof controls on the retained MSC-generated raw buffer entry."""
from fc_control import *
import view_combo
data=root/'air/artifacts/residual';out=root/'air/raw/residual'
full=root/'direct/artifacts/full'
prefix=full/'round.demand'
template=full/'round.demand-typed.original.ll'
source=full/'round.demand.metallib'
modes=['add','sub','mul','neg','raw']
types=['fixed','bare','observed']
def body(t,op,arm):
    # Keep the four x4 address-derived loads and the binding declarations.
    before=t[:t.index('  %37 = fptrunc')]
    trailing=t[t.index('  ret void'):]
    inputs=re.findall(r'^  (%[^ ]+) = load float, float addrspace\(1\)\*',before,re.M)
    assert len(inputs)==4
    emitted=[]
    for j,x in enumerate(inputs):
        a=['  %arg = bitcast float '+x+' to i32']
        if op=='raw':
            a=['  %result = bitcast float '+x+' to i32','  %f = bitcast i32 %result to float']
        else:
            for high,which in enumerate(['a','b']):
                if high:a+=['  %upper = lshr i32 %arg, 16']
                a+=[f'  %i{which} = trunc i32 %'+('upper'if high else 'arg')+' to i16',
                    f'  %h{which} = bitcast i16 %i{which} to half',
                    f'  %w{which} = call reassoc nsz arcp contract afn float @air.convert.f.f32.f.f16(half %h{which})']
            a+=['  %f = f'+op+' float %wa, %wb'] if op!='neg'else ['  %sum = fadd float %wa, %wb','  %f = fneg float %sum']
            a+=['  %result = bitcast float %f to i32']
        if arm!='observed':
            a+=['  %n = fptrunc float %f to half','  %h = bitcast half %n to i16','  %bare = zext i16 %h to i32']
        if arm=='fixed':
            a+=['  %sh = lshr i32 %result, 16','  %sign = and i32 %sh, 32768',
                '  %abs = and i32 %result, 2147483647','  %bad = icmp ugt i32 %abs, 2139095040',
                '  %bits = lshr i32 %result, 13','  %pay = and i32 %bits, 511',
                '  %p = or i32 %pay, %sign','  %nan = or i32 %p, 32256',
                '  %fixed = select i1 %bad, i32 %nan, i32 %bare']
        a+=[f'  %offset = add i64 %32, {j}',
            '  %ptr = getelementptr i32, i32 addrspace(1)* %res_heap.1.unpack31, i64 %offset',
            '  store i32 %'+('result'if arm=='observed'else arm)+', i32 addrspace(1)* %ptr, align 4']
        emitted.extend(re.sub(r'%([a-z]+)(?![\w.])',fr'%v{j}.\1',line)for line in a)
    return before+'\n'.join(emitted)+'\n'+trailing
def host():
    text=(src/'sweep.m').read_text()
    text=once(text,'#include "../../replay/src/archive.h"','#include "archive.h"')
    text=text[:text.index('static unsigned errors')]+(src/'residual_oracle.inc').read_text()+text[text.index('int main'):]
    text=once(text,'assert(argc>=4 && argc<=10);','assert(argc==6);prepare();\n    enum Kind kind=(enum Kind)atoi(getenv("PAIR_OP"));')
    text=once(text,'=i?MTLSizeMake(64,1,1):MTLSizeMake(8,4,1)','=MTLSizeMake(64,1,1)')
    text=once(text,'=i?64:32;','=64;')
    text=once(text,'count/(i?256:32)','count/256')
    text=once(text,'i?MTLSizeMake(64,1,1):MTLSizeMake(8,4,1)','MTLSizeMake(64,1,1)') if 'i?MTLSizeMake' in text else text
    text=once(text,'batch,first,last,kernel,words,errors,canary_errors,first_output,last_output,gpu_us',
          'first,last,words,repair_bad,native_bad,float_bad,different,nans,noncanon,any_bad,guard,first_bad,repair,native,producer,total_us')
    text=text[:text.index('        for(unsigned i=0;i<kernels;i++){',text.index('check(cmd.status=='))]+'''        uint64_t guard=0;
        for(id<MTLBuffer> b in ys){
            const uint32_t *v=b.contents;
            for(unsigned k=count;k<count+64;k++)guard+=v[k]!=0xadadadad;
        }
        compare(base,input,((id<MTLBuffer>)ys[0]).contents,((id<MTLBuffer>)ys[1]).contents,((id<MTLBuffer>)ys[2]).contents,count,kind,guard,
                1.e6*(cmd.GPUEndTime-cmd.GPUStartTime));
        fflush(stdout);
    }
}}
'''
    return text
def file(op,k):return data/(op+'-'+k+'.metallib')
def build(task):
    if task=='run':
        for p in data,out:p.mkdir(exist_ok=True)
    assert unwrap(source.read_bytes())==template.with_suffix('.bc').read_bytes()
    t=lp.typed(unwrap(source.read_bytes()))
    assert t.replace('nocallback ','').split('source_filename',1)[1]==template.read_text().split('source_filename',1)[1]
    records=[]
    for op in modes:
        for k in types:
            f=file(op,k);a=body(t,op,k)
            assign(task,f.with_suffix('.ll'),a)
            assign(task,f,pack(source.read_bytes(),assemble(a)))
            records.append([op,k,sha(f),sha(f.with_suffix('.ll')),sha(source),sha(lp.metal())])
    save(out/'programs.csv','op form lib input parent tool',records,task)
    program=data/'pairs.m';exe=data/'pairs'
    assign(task,program,host())
    if task=='run'and not exe.exists():
        sp.run(['xcrun','clang','-O3','-fobjc-arc','-ffp-contract=off','-I',root/'replay/src',
               program,'-framework','Foundation','-framework','Metal','-o',exe],check=True)
    save(out/'host.csv','oracle driver exe',[[sha(src/'residual_oracle.inc'),sha(program),sha(exe)]],task)
if __name__=='__main__' and sys.argv[2]=='build':build(sys.argv[1])
def measure(task,n,picked):
    assert 1<=n<=1024 and all(op in modes for op in picked)
    summary=[]
    for op in picked:
        name=f'{op}-{n}'
        dest=data/name;target=out/(name+'.csv')
        files=[file(op,k)for k in types]
        cmd=[data/'pairs',dest,str(n),*files]
        stamp=json.dumps(dict(argv=list(map(str,cmd)),PAIR_OP=modes.index(op),host=sha(data/'pairs'),libs=list(map(sha,files))))
        meta=out/(name+'.json')
        if task=='run' and not target.exists():
            dest.mkdir(exist_ok=True)
            assign(task,meta,stamp)
            with target.open('x')as f,(out/(name+'.log')).open('x')as e:
                sp.run(cmd,env=dict(os.environ,PAIR_OP=str(modes.index(op))),stdout=f,stderr=e,check=True,timeout=420)
        assign('audit',meta,stamp)
        groups=rows(target)
        assert len(groups)==n
        for i,r in enumerate(groups):
            first=i if n==1024 else (i*439+1023)%1024
            assert int(r['first'],16)==first<<22 and int(r['last'],16)==((first+1)<<22)-1
            assert int(r['words'])==1<<22 and r['guard']=='0' and float(r['total_us'])>0
        counts=[sum(int(r[k]) for r in groups)for k in 'words repair_bad native_bad float_bad different nans noncanon any_bad guard'.split()]
        print(name,*counts,flush=True)
        bins=[dest/(f.name+'.archive')for f in files]
        extract=out/(name+'.extract')
        if task=='run'and not extract.exists():assign(task,extract,sp.check_output([root/'agx/scripts/extract',*bins]))
        images=[p.with_suffix('.archive.bin')for p in bins]
        for p,q in zip(bins,images,strict=True):
            assert q.stat().st_size and p.read_bytes().count(q.read_bytes())==1
        summary.append([op,n,*counts,sha(target),*map(sha,bins),*map(sha,images),*[p.stat().st_size for p in images]])
    save(out/(f'summary-{n}-'+''.join(str(modes.index(k))for k in picked)+'.csv'),
        'op chunks words repair_bad native_bad float_bad different nans noncanon any_bad guard results a0 a1 a2 n0 n1 n2 b0 b1 b2',summary,task)
if __name__=='__main__' and sys.argv[2]!='build':
    task,n,*picked=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run':held=view_combo.lock()
    measure(task,int(n),picked or modes)
