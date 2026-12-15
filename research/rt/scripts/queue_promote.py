"""Use stock LLVM as a CFG oracle only. Copy exactly the integer phi nodes
into the original typed AIR. Keep the rejected attempts and original module."""
from span_source import *
qdir=samples.parent/'queue';qlog=stats.parent/'queue'
for p in qdir,qlog:p.mkdir(exist_ok=True)
tool='/opt/homebrew/opt/llvm/bin/opt'
def local(s,route):
    assert ' alloca ' not in s
    alloc="  %queue.count = alloca i32, align 4\n  store i32 0, i32* %queue.count, align 4\n"
    i=s.index('\n',s.index('define void @main'))+1 if route=='msc' else s.index('b0:\n')+4
    s=s[:i]+alloc+s[i:]
    for lab in ('before','after'):
        key=f'%{lab}.n = load i32, i32 addrspace(1)* %{lab}.count, align 16'
        assert s.count(key)==1
        s=s.replace(key,f'%{lab}.n = load i32, i32* %queue.count, align 4')
    for name in ('next','blocked'):
        key=f'  store i32 %before.{name}, i32 addrspace(1)* %before.count, align 16'
        assert s.count(key)==1
        s=s.replace(key,key+f'\n  store i32 %before.{name}, i32* %queue.count, align 4')
    return s
def parse(s):
    where=None;result={}
    for line in s.splitlines():
        if (m:=re.match(r'^([\w.]+):',line)):where=m[1]
        if re.match(r'^  %queue\.count\.\d+ = phi i32 ',line):
            assert where and where not in result
            result[where]=line
    assert len(result)==3,result
    assert not re.search(r'%queue\.count = alloca',s)
    mapping={line.split()[0]:f'%queue.count.{j}' for j,line in enumerate(result.values())}
    for key,index in [('before',0),('after',2)]:
        v=one(s,r'^  %'+key+r'\.capacity = icmp ult i32 (%queue\.count\.\d+), 6$')
        assert mapping[v]==f'%queue.count.{index}'
    return {label:swap(line,mapping) for label,line in result.items()}
def invoke(r,src,title,cmd,mode):
    log=qlog/(r+'-'+title+'.log');dest=qdir/(r+'-'+title+'.ll')
    if mode=='probe' and not log.exists():
        z=sp.run(cmd,input=src,capture_output=True,text=True)
        log.write_text(' '.join(cmd)+'\n'+str(z.returncode)+'\n'+z.stderr)
        if not z.returncode:dest.write_text(z.stdout)
    lines=log.read_text().splitlines()
    if lines[1]!='0':
        if mode=='probe':print(title,'reject',lines[2:4])
        return None
    return parse(dest.read_text())
def splice(s,ph):
    # The promotion removes two named loads. Substitute the new reaching
    # definitions and add only the phis. Never pass LLVM's pointer types on.
    updated=[];seen=set()
    substitutions={'%before.n':'%queue.count.0','%after.n':'%queue.count.2'}
    for line in s.splitlines():
        if re.match(r'^  %(after|before)\.n = load',line):continue
        updated.append(swap(line,substitutions))
        if (m:=re.match(r'^([\w.]+):',line)) and m[1] in ph:
            seen.add(m[1]);updated.append(ph[m[1]])
    assert seen==set(ph)
    result='\n'.join(updated)+'\n'
    assert len(result.splitlines())==len(s.splitlines())+1
    return result
def test(h,route,mode):
    s=rewrite(Column(source(h,route)),route,6)
    src=local(s,route)
    r=h+'-'+route
    if mode=='probe':(qdir/(r+'-input.ll')).write_text(src)
    assert (qdir/(r+'-input.ll')).read_text()==src
    args=['-S','-passes=mem2reg','-','-o','-']
    # The stripped file goes to stock LLVM for phi placement only.
    text=re.sub(r'^target (?:triple|datalayout) = .*\n','',src,flags=re.M)
    prev=invoke(r,src,'apple',['metal-opt',*args],mode)
    stock=invoke(r,src,'stock',[tool,*args],mode)
    plain=invoke(r,text,'plain',[tool,*args],mode)
    assert plain
    if route=='msc':assert prev==plain,(prev,plain)
    if mode=='probe':print(h[:4],route,'phi blocks',list(plain))
    return splice(s,plain)
if __name__=='__main__':
    for h in (g,other):
        for route in ('msc','direct'):
            text=test(h,route,sys.argv[1])
            print(encode(h,route,'register6',text,'audit' if sys.argv[1]=='audit' else 'build').name)
