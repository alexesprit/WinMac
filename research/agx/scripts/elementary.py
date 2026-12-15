"""Controlled floating unary experiments for the G17S archive scanner.
Use the prior signed test driver and study extractor without changing either.
"""
from operands import *
import re
from collections import Counter
d=a/'elementary';r=base/'raw/elementary'
for p in (d,r):p.mkdir(exist_ok=True)
ops={'exp':'fast::exp2($)','log':'fast::log2($)','sqrt':'fast::sqrt($)','rsqrt':'fast::rsqrt($)','inv':'1.0f / $',
     'pexp':'precise::exp2($)','plog':'precise::log2($)','psqrt':'precise::sqrt($)','prsqrt':'precise::rsqrt($)'}
fn={'exp':math.exp2,'log':math.log2,'sqrt':math.sqrt,'rsqrt':lambda x:1/math.sqrt(x),'inv':lambda x:1/x}
ops['recip']='fast::divide(1.f,$)'
fn['recip']=fn['inv']
fit=[k for k in ops if k!='recip']
compact=['exp','log','rsqrt','recip']
def digest(b):return hashlib.sha256(b).hexdigest()
def data(seed):
    return [(0.03125+((k*13+seed*7)%95)/16) if not seed else (0.1875+((k*83+23)%127)/32) for k in range(192)]
def low(x):return x[1:] if x.startswith('p') else x
def material(mode,order,items,delta=0):
    assert mode in ['full','save','bare']
    vector='float4 t=reinterpret_cast<device const float4*>(x)[i&31];'
    body=[ops[o].replace('$','t['+str(i)+']') for o,i in zip(items,order)]
    def check(i,v):
        words=[0xcccccccc]*8
        raw=v[(i%32)*4:(i%32)*4+4]
        if mode=='save':words[4:]=[bits(x) for x in raw]
        for j,(k,op) in enumerate(zip(order,items)):
            words[j+delta]=fn[low(op)](raw[k])
        return words
    if mode=='full':
        assert len(body)==4 and not delta
        text='reinterpret_cast<device uint4*>(out)[2*i]=as_type<uint4>(float4('+','.join(body)+'));'
    else:
        assert len(body)==1 and 0<=delta<=3
        text=f'out[8*i+{delta}]=as_type<uint>({body[0]});'
        if mode=='save':text+='reinterpret_cast<device uint4*>(out)[2*i+1]=as_type<uint4>(t);'
    return template.replace('// BODY',vector+text),check
def invoke(name,archive,mode,seed,save):
    output=sp.check_output([exe,d/(name+'.metal'),'test','0',archive,mode],input=struct.pack('<192f',*data(seed)))
    assert len(output)==2048
    save.write_bytes(output)
    return output
def test(output,seed,expect):
    actual=memoryview(output).cast('I');v=data(seed);worst=0.;ulp=0
    for i in range(64):
        want=expect(i,v)
        for j,target in enumerate(want):
            w=actual[i*8+j]
            if type(target)==int:assert w==target,(i,j,target,w)
            else:
                x,=struct.unpack('<f',w.to_bytes(4,'little'))
                err=abs(x-target)/max(1,abs(target))
                worst=max(worst,err);ulp=max(ulp,abs(int(w)-bits(target)))
                assert math.isfinite(x) and err<=2e-6,(i,j,x,target)
    return worst,ulp
def cases(label):
    if label=='pilot':
        for k in fit:
            yield k,'full',range(4),[k]*4,0
            yield k+'0','save',[0],[k],0
        return
    if label=='components':
        for op,m,i in itertools.product(fit,['save','bare'],range(4)):
            if m=='save' and i==0:continue
            yield m+op+str(i),m,[i],[op],0
        return
    if label=='held':
        for op in ['recip']:
            yield op,'full',range(4),[op]*4,0
            for i in range(4):yield 'save'+op+str(i),'save',[i],[op],0
        for op,i in itertools.product(compact,range(4)):
            for off in [1,2,3]:yield f'h{off}{op}{i}','save',[i],[op],off
        for mask in range(1,15):
            yield 'mix'+str(mask),'full',range(4),['log' if mask>>i&1 else 'exp' for i in range(4)],0
        return
    if label=='blind':
        for mask in range(1,15):
            yield 'invmix'+str(mask),'full',range(4),['recip' if mask>>i&1 else 'rsqrt' for i in range(4)],0
        for i,ops4 in enumerate(itertools.permutations(compact)):
            yield f'four{i}','full',range(4),list(ops4),0
        return
    raise ValueError(label)
def build(label):
    report=r/(label+'.csv')
    done={x['name'] for x in csv.DictReader(report.open())} if report.exists() else set()
    with report.open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow('name mode input functions offset bytes sha result0 result1 worst worst_ulp'.split())
        for name,mode,order,op,off in cases(label):
            if name in done:continue
            text,expected=material(mode,order,op,off)
            (d/(name+'.metal')).write_text(text)
            arc=d/(name+'.archive')
            answers=[];errs=[]
            for seed in (0,1):
                result=invoke(name,arc,'write' if seed==0 else 'load',seed,d/f'{name}.{seed}.out')
                answers.append(digest(result));errs.append(test(result,seed,expected))
            body=extract(arc)
            w.writerow([name,mode,''.join(map(str,order)),' '.join(op),off,len(body),digest(body),*answers,*[max(z) for z in zip(*errs)]])
            if label=='pilot':print(name,len(body),body.hex(' '),flush=True)
if __name__=='__main__':
    for label in sys.argv[1:]:build(label)
