"""Signed unary controls. For log2/rsqrt ensure the operated argument is positive.
New shader code and word oracles are synthetic. No extracted program dispatched.
"""
from elementary import *
from elementary_edits import scalar
from elementary_view import emit
folder=a/'modifier';reports=base/'raw/modifier'
for p in (folder,reports):p.mkdir(exist_ok=True)
suffix={0:'$',1:'(-$)',2:'fabs($)',3:'(-fabs($))'}
def valid(op):return range(4 if op in ('exp','recip') else 3)
def dataset(stage):
    if stage=='pilot':
        for op in compact:
            for sign in valid(op):
                for layout in ('save','full'):
                    yield op,layout,0,0,[sign]*(4 if layout=='full' else 1)
    if stage=='other':
        for op in compact:
            for sign in valid(op):
                for j in (1,2,3):
                    yield op,'save',j,0,[sign]
                    yield op,'save',j,j,[sign]
    if stage=='mix':
        for op in compact:
            for m in range(1,15):
                mask=[m>>j&1 for j in range(4)]
                yield op,'full',0,0,mask
                yield op,'full',0,0,[2*x for x in mask]
            if len(valid(op))==4:
                for fields in itertools.permutations(range(4)):
                    yield op,'full',0,0,list(fields)
def name(op,layout,j,off,mod):
    return f'{op}-{layout}-{j}-{off}-'+''.join(map(str,mod))
def source(op,layout,j,off,mod):
    order=list(range(4)) if layout=='full' else [j]
    plain,_=material(layout,order,[op]*len(mod),off)
    text=plain.replace('uint u=uint(a),v=uint(b);','')
    for ix,m in zip(order,mod):
        old=ops[op].replace('$',f't[{ix}]')
        new=ops[op].replace('$',suffix[m]).replace('$',f't[{ix}]')
        assert text.count(old)==1
        text=text.replace(old,new)
    return text
def signed(v,m):return (v,-v,abs(v),-abs(v))[m]
def inputs(case,seed):
    op,layout,j,off,mod=case
    order=list(range(4)) if layout=='full' else [j]
    fields=dict(zip(order,mod))
    raw=data(seed)
    for i in range(len(raw)):
        m=fields.get(i%4,0)
        neg=(i//4+i%4+seed)%2
        if op in ('rsqrt','log') and m in (0,1):neg=m
        if neg:raw[i]=-raw[i]
    def reference(i,values):
        t=raw[(i%32)*4:(i%32)*4+4]
        words=[0xcccccccc]*8
        if layout=='save':words[4:]=[bits(x) for x in t]
        for k,ix in enumerate(order):
            x=signed(t[ix],mod[k])
            assert x>0 or op in ('recip','exp')
            words[k+off]=fn[op](x)
        return words
    return raw,reference
def run(src,arc,mode,arg):
    ans=sp.check_output([exe,src,'test','0',arc,mode],input=struct.pack('<192f',*arg))
    assert len(ans)==2048
    return ans
def produce(case,stage):
    op,layout,j,off,mod=case
    key=name(*case);src=folder/(key+'.metal');arc=folder/(key+'.archive')
    text=source(*case)
    if not src.exists() and stage=='run':src.write_text(text)
    assert src.read_text()==text
    errors=[];answers=[]
    for seed in [0,1]:
        x,f=inputs(case,seed)
        out=folder/f'{key}.{seed}.out'
        if stage=='run' and not out.exists():
            out.write_bytes(run(src,arc,'load' if arc.exists() else 'write',x))
        ans=out.read_bytes()
        answers.append(digest(ans));errors.append(test(ans,seed,f))
    if stage=='run' and not arc.with_suffix('.bin').is_file():extract(arc)
    body=arc.with_suffix('.bin').read_bytes()
    orig=op if layout=='full' else scalar(op,j,off)
    original=(d/(orig+'.bin')).read_bytes()
    diff=changes(original,body)
    if not any(mod):assert original==body
    return [key,orig,len(body),len(body)-len(original),len(diff),' '.join(f'{pos}:{x:02x}>{y:02x}' for pos,x,y in diff[:8]),
            digest(body),*answers,*[max(z) for z in zip(*errors)]]
def controls(label,stage):
    path=reports/(label+'.csv')
    data=list(csv.DictReader(path.open())) if path.exists() else []
    done={v['key']:v for v in data}
    cases=list(dataset(label));assert len({name(*x) for x in cases})==len(cases)
    fp=path.open('a',buffering=1)
    w=csv.writer(fp)
    if not fp.tell():w.writerow('key plain bytes delta changes first hash result0 result1 worst ulp'.split())
    for v in cases:
        k=name(*v)
        if stage=='run' and k in done:continue
        row=produce(v,stage)
        if stage=='run':
            w.writerow(row)
            if label=='pilot':print(*row[:6],flush=True)
        else:assert list(done[k].values())==list(map(str,row))
    fp.close()
    assert len(list(csv.DictReader(path.open())))==len(cases)
    print(label,len(cases),flush=True)
if __name__=='__main__':
    for label in sys.argv[2:]:controls(label,sys.argv[1])

