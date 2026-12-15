"""Predict new destinations in old GPU text. Require an exact synthetic donor before execution."""
from image_fields import *
sys.path.insert(0,str(a/'study'))
from inspect_archive import sections,GPU_CPU
def text(t):
    o=t.stem('obj').read_bytes()
    cpu,target,kind,secs=sections(o)
    start,size,nrel=secs['__TEXT','__text']
    assert (cpu,target,kind,nrel)==(GPU_CPU,355,1,0)
    data=o[start:start+size]
    assert data.endswith(t.body()) and data.count(t.body())==1
    return data
def project(src,y):
    old=text(src)
    data=bytearray(old)
    base=len(old)-len(src.body())
    assert src._replace(textures=y.textures)==y
    assert sorted(y.textures)==sorted(src.textures)==list('0123')
    new={int(i):int(j) for i,j in zip(src.textures,y.textures)}
    if src.shape[2]=='t':
        seen=[]
        for pc,x in matches(src.body()):
            index=2*(x[8]&1)+((x[10]>>2)&1)
            seen.append(index)
            data[base+pc+8]=(x[8]&~1)|(new[index]>>1)
            data[base+pc+10]=(x[10]&~4)|((new[index]&1)<<2)
        if sorted(seen)!=list(range(4)):return
    else:
        def load(i):
            return data[i]&15==15 and data[i+1]==0 and data[i+2] in (3,67) and data[i+3]==0 and data[i+7]&124==32
        groups=[k for k in range(0,base-31,2) if all(load(k+j) for j in range(0,32,8))]
        if len(groups)!=1:return
        fields=[groups[0]+j+7 for j in range(0,32,8)]
        if sorted(data[k]&3 for k in fields)!=list(range(4)):return
        for i in fields:data[i]=(data[i]&~3)|new[data[i]&3]
    return bytes(data)
def train():
    for dim in '23ab':
        for abi in 'tc':
            group=[t for t in perms() if t.shape==dim+'f'+abi+'4' and t.colors=='0123']
            yield from itertools.combinations(group,2)
def patch(x,y,candidate,tag,execute):
    b=text(x)
    assert b!=candidate and text(y)==candidate and len(b)==len(candidate)
    arc=x.stem('archive').read_bytes()
    assert arc.count(b)==1
    stem=d/(tag+'-'+x.key()+'--'+y.key())
    path=Path(str(stem)+'.archive')
    updated=arc.replace(b,candidate)
    if execute:
        path.write_bytes(updated)
    assert path.read_bytes()==updated
    results=[]
    for seed in (0,1):
        dest=Path(str(stem)+'.'+str(seed)+'.out')
        if execute: x.command(seed,'load',path,dest,y)
        data=dest.read_bytes()
        assert data==y.inputs(seed)[1]==y.stem(str(seed)+'.out').read_bytes()
        changed=sum(l!=v for l,v in zip(data,x.stem(str(seed)+'.out').read_bytes()))
        assert changed
        results.extend([changed,sha(data)])
    return [sha(updated)]+results
def run(pairs,label,execute):
    count=Counter()
    with (r/(label+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('src donor stage exact fields changed archive count0 output0 count1 output1'.split())
        for x,y in pairs:
            guess=project(x,y)
            stage='main' if x.shape[2]=='t' else 'constant'
            if guess is None or guess!=text(y):
                w.writerow([x.key(),y.key(),stage,0]);count[stage,'miss']+=1;continue
            changes=delta(text(x),guess)
            off=len(guess)-len(x.body())
            assert all((i>=off)==(stage=='main') for i,u,v in changes)
            desc=' '.join(f'{i-(off if stage=="main" else 0)}:{u:02x}>{v:02x}' for i,u,v in changes)
            tail=patch(x,y,guess,label,execute)
            w.writerow([x.key(),y.key(),stage,1,desc,len(changes),*tail]);count[stage,'hit']+=1
    print(count)
if __name__=='__main__':run(train(),'switch',sys.argv[1]=='run')
