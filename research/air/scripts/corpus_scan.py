"""Count typed pointers separately from scalar data. A structural match is not an alias proof."""
from corpus_make import *
from collections import Counter,defaultdict
import re
var=r'%[-.$\w]+'
ssa=re.compile(var)
load=re.compile(r'^  ('+var+r') = load (?P<vol>(?:(?:atomic|volatile) )*)(.+?), (.+)$')
barrier=re.compile(r'call void @air\.[-\w.]*barrier\(')
cast=re.compile(r'^  ('+var+r') = ((?:bitcast|getelementptr|add|mul|zext|lshr|shl|sext|trunc|and|or|sub|xor|extractelement|inttoptr|ptrtoint|select) .+|(?:tail )?call i32 @llvm\.umin\.i32\(.+)$')
spelling=re.compile(r'^(?: addrspace\((\d+)\))?\* (.+)$')
def unpack(line):
    m=load.match(line);assert m,line[:200]
    dst,vol,t,rest=m.groups()
    assert rest.startswith(t),line[:235]
    ptr=spelling.fullmatch(rest[len(t):]);assert ptr,line[:235]
    space,addr=ptr.groups()
    addr=addr.split(', align ')[0].split(', !')[0]
    kind='ptr' if t.endswith('*') else 'i64' if t=='i64' else 'agg' if 'addrspace(' in t or t.startswith(('{','%','[')) else 'value'
    return dst,vol,t,int(space or 0),kind,addr
def scan(h,arm,p):
    text=p.read_text()
    assert text.count('\ndefine ')==1
    seen={};shape={};nextid={};stats=Counter();rows0=[];kinds=Counter()
    b=0;epoch=0
    def normalize(s):
        return ssa.sub(lambda m:shape.get(m[0],m[0]),s)
    def bind(name,rhs):
        key=normalize(rhs)
        shape[name]=nextid.setdefault(key,'~'+str(len(nextid)))
    def sample(typ,addr,space,kind,dst,i,mode):
        key=mode,space,typ,addr
        coarse='ptr' if kind=='ptr' else 'value'
        if key in seen:
            loc,block,ep,other=seen[key]
            cross=('same' if block==b else 'other')+('-bar' if epoch>ep else '-no')
            if epoch>ep or block==b:
                rows0.append([h,arm,mode,space,kind,typ,cross,loc,i,ep,epoch,other,dst])
            if ep!=epoch and block==b:
                stats[mode+str(space)+coarse]+=1
            if ep!=epoch:stats['any'+mode+str(space)+coarse]+=1
            if mode=='tree' and block==b:stats['repeat'+str(space)+coarse]+=1
        seen[key]=(i,b,epoch,dst)
    for i,line in enumerate(text.splitlines(),1):
        if not line.startswith('  '):
            if line and ':' in line and not line.startswith((';','!','@','%','target','source_')):b+=1
            continue
        if 'barrier' in line and barrier.search(line):epoch+=1
        if ' = load ' in line:
            name,vol,t,space,kind,addr=unpack(line)
            kinds[space,kind]+=1
            stats['load']+=1
            stats['volatile']+=int(bool(vol))
            stats['invariant']+=int('!invariant.load' in line)
            if not vol and space in (1,2):
                sample(t,addr,space,kind,name,i,'exact')
                sample(t,normalize(addr),space,kind,name,i,'tree')
                if space==2:bind(name,'load '+t+' '+addr)
        elif (m:=cast.fullmatch(line)):
            bind(m[1],m[2])
    assert stats['load']==text.count(' = load ')
    stats['barrier']=epoch
    for (space,k),n in kinds.items():stats['loads'+str(space)+k]+=n
    return stats,rows0,kinds
fields=['load','barrier','invariant','volatile']+['loads'+str(space)+kind for space in (0,1,2,3) for kind in ('ptr','i64','agg','value')]+[mode+str(space)+kind for mode in ('exact','tree','anyexact','anytree','repeat') for space in (1,2) for kind in ('ptr','value')]
def listing(arm):
    if arm=='msc':
        for record0 in census():
            h=record0['hash']
            yield h,local/(h+'.ll')
    elif arm=='direct':
        for rec in rows(root/'rt/artifacts/hot.csv'):
            h=rec['hash']
            yield h,root/'direct/artifacts/rt'/(h+'-rt-final.ll')
    elif arm=='control':
        for p in sorted((root/'air/artifacts/table').glob('walk-*-device.ll')):yield p.stem,p
    else:raise ValueError(arm)
def inventory(task,arm):
    data=[];sites=[];total=Counter();modules=Counter()
    for i,(h,p) in enumerate(listing(arm)):
        st,pairs,kinds=scan(h,arm,p)
        assert not (set(st)-set(fields)),set(st)-set(fields)
        if arm=='control':
            n=int(h.split('-')[-2])
            assert st['exact1ptr']==st['tree1ptr']==st['barrier']==n-1
        if arm=='msc':assert st['barrier']>=p.read_text().count('call void @air.wg.barrier(')
        data.append([h,arm,sha(p),*[st[z] for z in fields]])
        sites+=pairs
        total.update(st)
        modules.update(k for k in st if st[k])
        if (i+1)%128==0:print(i+1,h,flush=True)
    write(record/(arm+'-inventory.csv'),'hash arm ir '+' '.join(fields),data,task)
    write(record/(arm+'-pairs.csv'),'hash arm mode space kind type crossing first second before after value1 value2',sites,task)
    print(arm,len(data),'programs',len(sites),'pairs')
    for col in fields:
        if total[col]:print(col,modules[col],total[col])
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for name in steps:inventory(task,name)
