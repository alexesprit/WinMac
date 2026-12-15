"""Four-column selector signatures at the SSA / DXIL / two AIR boundaries."""
from series import *
from traversal import names,label
from collections import Counter,defaultdict
direct=root/'direct/artifacts/rt'
results=r/'coeff';results.mkdir(exist_ok=True)
def signature(tests,choices):
    users=defaultdict(list)
    for v,m,x,y in choices:
        users[m].append((v,x,y))
    for idx,lut in tests.items():
        for start in (1,2):
            levels=list(range(start,8))
            if not all(n in lut and len(users[lut[n]])==4 for n in levels):continue
            trees={v:(n,y) for n in levels for v,x,y in users[lut[n]]}
            ends=set(trees)-{y for n,y in trees.values()}
            if len(ends)!=4:continue
            for v in ends:
                visited=set()
                while v in trees:
                    k,v=trees[v]
                    if k in visited:break
                    visited.add(k)
                if visited!=set(levels):break
            else:
                yield idx,start
                break
def candidates(stage,text):
    if stage=='ssa':
        small=dict(re.findall(r'\n(c\d+) i32 int ([1-7])(?=\n)',text.split('\nblock ',1)[0]))
        for src in text.split('\nblock ')[1:]:
            if ' i1 cmp 32 ' not in src or src.count(' i32 select ')<24:continue
            b=src.split('\n',1)[0]
            if not re.search(r'\ncond v\d+ b\d+ '+b+r'\s*$',src):continue
            tests=defaultdict(dict)
            for v,idx,c in re.findall(r'\n(v\d+) i1 cmp 32 (v\d+) (c\d+)',src):
                if c in small:tests[idx][int(small[c])]=v
            for idx,start in signature(tests,re.findall(r'\n(v\d+) i32 select (v\d+) (v\d+) (v\d+)',src)):
                if '\n'+idx+' i32 phi ' in src:yield b,idx,start,src.count('call dx.op.rawBufferLoad.'),src
        return
    for src in text.split('\n\n'):
        if ' = icmp eq i32 ' not in src or src.count(' = select i1 ')<24:continue
        m=label.match(src)
        if not m:continue
        b='%'+(m[1] or m[2])
        if not re.search(r'\n  br i1 %\w+, label %\w+, label '+b+r'(?:, !llvm\.loop !\d+)?\s*$',src):continue
        tests=defaultdict(dict)
        for v,idx,c in re.findall(r'\n  (%\w+) = icmp eq i32 (%\w+), ([1-7])(?=\n)',src):
            tests[idx][int(c)]=v
        choices=re.findall(r'\n  (%\w+) = select i1 (%\w+), i32 (%[-.\w]+), i32 (%[-.\w]+)',src)
        for idx,start in signature(tests,choices):
            if '\n  '+idx+' = phi i32 ' in src:
                yield b,idx,start,src.count(' = load ')+src.count('@dx.op.rawBufferLoad.'),src
def paths(h):
    return {'ssa':direct/(h+'.ssa'),'dxil':file(h,'.dxil.dis'),
            'msc':file(h,'-typed.original.ll'),'direct':direct/(h+'-rt-final.ll')}
def scan(mode):
    table=[];n=Counter()
    keys=list(csv.DictReader((r/'series.csv').open()))
    for j,q in enumerate(keys):
        h=q['hash']
        for stage,path in paths(h).items():
            text=path.read_text()
            data=list(candidates(stage,text))
            n[stage,len(data)]+=1
            for b,v,start,ld,s in data:
                table.append([h,q['family'],stage,b,v,start,ld,len(s.splitlines())-1,hashlib.sha256(s.encode()).hexdigest()])
        if j%32==0:print(j,h,flush=True)
    p=results/'sites.csv'
    if mode=='run':
        with p.open('w') as f:
            w=csv.writer(f);w.writerow('program family stage block index first loads lines digest'.split());w.writerows(table)
    assert list(csv.reader(p.open()))[1:]==[list(map(str,x)) for x in table]
    print(len(keys),len(table),n)
if __name__=='__main__':scan(sys.argv[1])
