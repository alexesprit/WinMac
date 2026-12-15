"""Compare placement of the same uniform data using the previous paired timestamp host."""
from bank_split import *
import meta_clock as clock,meta_ordered
from statistics import median
ordered=os.environ.get('BANK_UNORDERED')!='1'
timer=dest/('bank-ordered' if ordered else 'bank-timer');ts=logs/('ordered' if ordered else 'timing')
ts.mkdir(exist_ok=True)
def source_clock():
    code=meta_ordered.ordered() if ordered else clock.timing_src()
    code=code.replace('64*words+lanes<=65536','words+512<=65536 && groups<=4096')
    a=code.index('    std::vector<U> expected(');z=code.index('    check([dev supportsCounterSampling')
    code=code[:a]+'''    std::vector<U> expected(lanes+64,0xcccccccc);
    for(U i=0;i<lanes;i++){
        U h=i^in[2*64+8];
        for(U j=0;j<words;j++)h=h*16777619u^in[512+j];
        expected[i]=h^in[2*64+9];
    }
''' + code[z:]
    x='        [e setBuffer:x offset:0 atIndex:0];'
    assert code.count(x)==1
    return code.replace(x,x+'''
        [e setBuffer:x offset:512 atIndex:2];
        [e setBuffer:x offset:768 atIndex:3];''')
def build_clock(task):
    p=timer.with_suffix('.mm')
    if task=='run':
        p.write_text(source_clock())
        sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',timer],check=True)
    assert p.read_text()==source_clock()
    save(ts/'clock.csv','source binary',[[sha(p),sha(timer)]],task)
panels={'common':['base','device','tail','spill'],'order':['base','half','lead','tail-d']}
def validate(path,n,groups):
    c=path.read_bytes();count=64*groups
    assert len(c)==(count+64)*4 and c[-256:]==b'\xcc'*256
    # Separate spot check of the full C++ output oracle.
    values=[meta.val(k+512) for k in range(n)]
    for i in [0,1,31,32,63,64,count//2,count-1]:
        v=i^meta.val(136)
        for x in values:v=(v*16777619^x)&0xffffffff
        assert word(c,i)==v^meta.val(137)
def run_panel(task,key,n,g,rev,cases,example_fn=split):
    assert timer.with_suffix('.mm').read_text()==source_clock()
    order=list(reversed(cases)) if rev else cases
    a=ts/f'{key}-{n}-{g}-{rev}'
    cols=[a.with_suffix('.'+e) for e in ['csv','log','bin','json']]
    result,err,ref,record=cols
    programs=[example_fn(n,k) for k in order]
    paths=[dest/e.name for e in programs]
    for e in programs:
        if e.text:assert e.path('metal').read_text()==e.text
        else:assert e.path('metal').read_bytes().startswith(b'MTLB')
    args=[timer,str(n),str(g),'11','32',ref,*paths]
    if task=='run' and not record.exists():
        with result.open('w') as out,err.open('w') as note:
            sp.run(args,stdout=out,stderr=note,check=True,timeout=100)
        files=[timer,timer.with_suffix('.mm'),*cols[:3]]
        for e in programs:files.extend(e.path(k) for k in ('archive','metal','bin','obj'))
        record.write_text(json.dumps(dict(args=list(map(str,args)),files={str(p):sha(p) for p in files}),indent=2))
    data=json.loads(record.read_text())
    assert data['args']==list(map(str,args)) and all(sha(Path(p))==v for p,v in data['files'].items())
    assert f'passed=48 lanes={g*64} guard=64' in err.read_text()
    validate(ref,n,g)
    rows0=read(result);assert len(rows0)==48
    clocks=defaultdict(list)
    for i,r in enumerate(rows0):
        trial,pos=divmod(i,4);idx=(trial+pos)%4
        assert (int(r['trial']),int(r['position']),int(r['index']))==(trial,pos,idx)
        assert int(r['end'])>int(r['begin'])>0 and float(r['us'])>0
        if i:assert int(r['begin'])>=int(rows0[i-1]['end'])
        if trial:clocks[order[idx]].append(float(r['us']))
    data=[]
    for k in cases:
        u=clocks[cases[0]];v=clocks[k]
        assert len(u)==len(v)==11
        delta=[100*(y/x-1) for x,y in zip(u,v)]
        data.append([key,n,g,rev,k,median(u),median(v),round(median(delta),4),sum(r<0 for r in delta),min(delta),max(delta),sha(result),sha(ref)])
    print(key,n,g,rev,*[(v[4],round(v[6],2),v[7]) for v in data],flush=True)
    return data
def measure(task,key,g,numbers,modes,lookup=split):
    data=[]
    for rev in (0,1):
        for n in (reversed(numbers) if rev else numbers):
            data+=run_panel(task,key,n,g,rev,modes,lookup)
    for n in numbers:assert len({z[-1] for z in data if z[1]==n})==1
    save(ts/f'{key}-{g}.csv','panel words groups reverse mode base us change wins min max trace ref',data,task)
if __name__=='__main__':
    task,*opts=sys.argv[1:]
    if opts==['build']:build_clock(task)
    else:
        key,g=opts
        measure(task,key,int(g),primary,panels[key])
