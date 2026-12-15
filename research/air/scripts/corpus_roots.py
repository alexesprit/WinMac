"""Follow typed read-only argument fields, never the objects referenced by the fields."""
from corpus_scan import *
from container_air import pack
from types import FunctionType
import loop_panel as lp
work=local/'stable'
reports=record/'stable'
for d in work,reports:d.mkdir(exist_ok=True)
a53='a53a7977fe762268'
other='369cbe906ea72764'
hair='0a5ecfee6b79e13b'
matrix='f8425d3c03df62a0'
nohair='5cf00dc39042edaf'
gather='776d835da5ffa646'
resolve='8c9910d177e922b6'
pilot=[a53,other,hair,matrix,nohair,gather,resolve]
def selected():
    return list(dict.fromkeys(pilot+[row['hash'] for row in rows(record/'msc-inventory.csv') if int(row['tree2ptr'])+int(row['tree2value'])]))
def stable_fields(t):
    status={int(idx):int(slot) for idx,slot in re.findall(r'^!\d+ = !\{i32 (\d+), !"air.indirect_buffer", !"air.location_index", i32 (\d+), i32 1, !"air.read", !"air.address_space", i32 2,',t,re.M)}
    sig,=re.findall(r'^define void @main\((.*)\) [^\n]*\{$',t,re.M)
    args=sig.split(', ')
    address={}
    for i,slot in status.items():
        assert args[i].endswith('addrspace(2)* %'+str(i))
        address['%'+str(i)]=slot
    matches={};counts=Counter()
    for pos,line in enumerate(t.splitlines(),1):
        if not line.startswith('  ') or 'addrspace(2)*' not in line:continue
        if ' = load ' in line:
            name,vol,tp,space,kind,addr=unpack(line)
            if space!=2:continue
            assert not vol and '!invariant.load' not in line
            if addr in address:
                slot=address[addr]
                matches[pos]=(slot,name)
                counts[slot]+=1
            else:counts[-1]+=1
        elif ' = bitcast ' in line or ' = getelementptr ' in line:
            target=line.strip().split(' ',1)[0]
            for v in re.findall(r'addrspace\(2\)\* ('+var+')',line):
                if v in address:
                    assert target not in address
                    address[target]=address[v]
    return matches,counts
def mark(t,slots=(0,1,2)):
    m,c=stable_fields(t)
    i=1+max(map(int,re.findall(r'^!(\d+) =',t,re.M)))
    out=t.splitlines(keepends=True)
    for n,(slot,name) in m.items():
        if slot in slots:
            assert out[n-1].startswith('  '+name+' = load ')
            out[n-1]=out[n-1].rstrip('\n')+f', !invariant.load !{i}\n'
    return ''.join(out)+f'!{i} = !{{}}\n',c
def prepare(task):
    info=[]
    seq=selected()
    for i in range(0,len(seq),32):
        missing=[local/(h+'.dxil') for h in seq[i:i+32] if not (local/(h+'.dxil.dis')).exists()]
        if task=='run' and missing:
            sp.run([root/'msc/artifacts/dump',*missing],env=dict(os.environ,DXC_LIB=str(d3d/'libdxcompiler.dylib')),check=True)
    for h in seq:
        f=local/(h+'.dxil.dis')
        dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',f.read_text()).groups()
        t=(local/(h+'.ll')).read_text()
        fields,c=stable_fields(t)
        info.append([h,*dims,sha(f),sha(t.encode()),c[0],c[1],c[2],c[-1],len(fields)])
    write(reports/'selected.csv','hash x y z dis original heap samplers root unknown covered',info,task)
    print(len(seq),'programs by slot',list(map(sum,zip(*(x[6:] for x in info)))))
plans={'repack':(False,'verify'),'stable':(True,'verify'),'early':(False,'function(early-cse<memssa>)'),
       'combined':(True,'function(early-cse<memssa>)'),'gvn':(False,'function(gvn)'),'proved':(True,'function(gvn)')}
def file(h,k):return (work/h/(k+'.metallib')) if k!='baseline' else local/(h+'.metallib')
def change(task,h,k,b,t):
    p=file(h,k)
    if k=='baseline':return b,t
    p.parent.mkdir(exist_ok=True)
    pp=p.with_suffix('.ll')
    flag,mode=plans[k]
    text=mark(t)[0] if flag else t
    if task=='run' and not p.exists():
        o=sp.check_output([lp.metal(),'-passes='+mode,'-o','-','-'],input=text.encode())
        w=lp.word(o)
        out=lp.typed(w)
        pp.write_text(out)
        p.write_bytes(pack(b,w))
    w=p.read_bytes();bc=unwrap(w)
    x=pp.read_text()
    assert pack(b,bc)==w
    if task=='run':assert lp.typed(bc)==x
    assert x.count('call void @air.wg.barrier(')==t.count('call void @air.wg.barrier(')
    assert x.count('store ')==t.count('store '),(h,k,'store')
    before=lp.edges(t);after=lp.edges(x)
    assert all(before[a]==after[a] for a in before.keys()|after.keys() if a.startswith('air.') and ('barrier' in a or 'write' in a or 'atomic' in a))
    return w,x
def choose(label):
    return pilot if label=='pilot' else [h for h in selected() if h not in pilot]
def tags(label):
    return ['baseline',*plans] if label=='pilot' else ['baseline','stable','early','combined']
def build(task,label):
    data=[]
    for h in choose(label):
        b=file(h,'baseline').read_bytes();t=(local/(h+'.ll')).read_text()
        for k in tags(label):
            w,x=change(task,h,k,b,t)
            cc=Counter()
            for line in x.splitlines():
                if ' = load ' not in line:continue
                _,vol,tp,space,kind,addr=unpack(line)
                cc[space]+=1
                if space==2 and kind=='ptr':cc['ptr']+=1
            data.append([h,k,sha(w),sha(x.encode()),len(w),x.count(' = load '),cc[1],cc[2],cc['ptr'],cc[3],x.count('!invariant.load'),x.count('call void @air.wg.barrier(')])
        print(h,[(r[1],*r[6:9]) for r in data[-len(tags(label)):]],flush=True)
    write(reports/(label+'.csv'),'hash tag lib text bytes loads device constant pointers tg flags barriers',data,task)
if __name__=='__main__':
    guard=lock()
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='prepare':prepare(task)
        else:build(task,step)
