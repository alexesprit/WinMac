"""Search for more discriminating *synthetic* inputs on CPU only."""
from whole_run import *
import json,itertools
def build_search():
    source=(root/'rt/src/whole_cpu.cpp').read_text()
    intro=source.index('    // Host-only adverse')
    inject='''
    for(int i=7;i<argc;i++){
        U slot,off,x;
        assert(sscanf(argv[i],"%u:%u:%u",&slot,&off,&x)==3);
        if(in.buf.count(slot)){
            assert(off%4==0);in.buf.at(slot).at(off/4)=x;
        } else {
            auto &im=in.tex.at(slot);assert(im.kind<4096 && slot!=277);
            for(auto &v:im.data)v.at(off)=x;
        }
    }
    '''
    source=source[:intro]+inject+source[intro:]
    old='    if(bad)return 2;'
    source=source.replace(old,'''    for(auto [slot,n]:perSlot){
        std::set<U> seen;
        if(!n)continue;
        auto &im=in.tex.at(slot);
        for(U j=0;j<im.data.size();j++)if(owner[slot][j])for(U x:im.data[j]){
            if(!std::isfinite(number(x)))issueSummary++;
            else if(x)seen.insert(x);
        }
        printf("out,%u,%zu\\n",slot,seen.size());
    }
    printf("invalid,%u,0\\n",issueSummary);
    if(bad)return 2;''').replace('    for(auto [slot,n]:perSlot){','    U issueSummary=0;for(auto [slot,n]:perSlot){')
    (a/'search.cpp').write_text(source)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',a,'-I',root/'rt/src',a/'search.cpp','-o',a/'search'],check=True)
def bit(v):return v&0xffffffff if isinstance(v,int) else struct.unpack('<I',struct.pack('<f',v))[0]
def trial(values,n=1,watch=0,h=g):
    fields=[f'{i}:{j}:{bit(k)}' for (i,j),k in values.items()]
    result=sp.run([a/'search',a/(h+'.ops'),a/(h+'.slots'),'1',str(n),'-',str(watch),*fields],capture_output=True,text=True,timeout=5)
    row={'args':fields,'rc':result.returncode,'log':result.stderr,'n':n}
    if result.stdout:
        lines=list(csv.reader(result.stdout.splitlines()))[1:]
        row['hit']=[int(b) for b,visits,limit in lines if b.isdigit() and int(visits)]
        row['diversity']={s:int(c) for b,s,c in lines if b=='out'}
        row['steps']=int(re.search('steps=(\\d+)',result.stderr)[1])
        row['invalid']=int(lines[-1][1]);row['uniform']='nonuniform=0' in result.stderr
    return row
def show(q):
    print(q['args'][:6],'blocks',len(q.get('hit',[])),'steps',q.get('steps'),'distinct',sum(q.get('diversity',{}).values()),'nonfinite',q.get('invalid'),'bad',q['rc'],q['log'].splitlines()[0][:96] if q['rc'] and q['log'] else '')
def pilot():
    x={(291,60):1}
    y={(117,992):-0.25,(117,1000):1.,(117,2848):1.5}
    z={(117,2264):-1.,(117,2332):1.}
    values=[{},x,y,z,x|y,x|z,y|z,x|y|z,{(87,0):0x3fffffff}]
    with (r/'search-pilot.jsonl').open('w',buffering=1) as f:
        for v in values:
            q=trial(v);show(q);f.write(json.dumps(q)+'\n')
if __name__=='__main__':
    if 'build' in sys.argv:build_search()
    if 'pilot' in sys.argv:pilot()
def words(h=g):
    rec=list(csv.DictReader((r/(h+'-memory.csv')).open()))
    allwords={(int(x['slot']),j) for x in rec for j in range(int(x['offset']),int(x['end']),4)}
    return sorted(allwords-{(999,1092),(117,2412),(117,2416),(117,2420),(117,2424),(25,900),(25,904),
                            (24,576),(24,592),(24,596),(117,1048),(117,1200)})
def pattern(seed,i,j):
    if seed<5:return (0.125,0.25,0.5,1.,2.)[seed]
    x=((seed*769+i*991+j*29)*0x7feb352d)&0xffffffff
    x=((x^(x>>16))*0x846ca68b)&0xffffffff
    return (1+((x>>16)&15))/32.
def profile(seed,slots,change=0):
    d={(i,j):pattern(seed,i,j) for i,j in words() if i in slots}
    if change&1:d.update({(291,60):1,(117,2568):4.})
    if change&2:d.update({(117,992):-0.25,(117,1000):1.,(117,2848):1.5})
    if change&4:d.update({(291,452):1,(291,376):0.5})
    if change&8:d.update({(117,2264):-1.,(117,2332):1.,(87,0):0x3fffffff})
    return d
def score(q):
    if q['rc'] or q['invalid'] or not q['uniform']:return 0
    return len(q['hit'])+sum(min(n,32) for n in q['diversity'].values())/2
def scan():
    def probes():
        allslots=sorted({i for i,j in words()})
        for ch in [1,3,5,7,15]:yield 0,[],ch
        for i in allslots:
            for ch in [0,3]:yield 1,[i],ch
        for s in range(10):
            for p in [allslots,[24,25,27,115,116,117,274,291,292],[117,274],[274,291]]:
                for ch in [0,3,15]:yield s,p,ch
    table=[]
    with (r/'search-tables.jsonl').open('w',buffering=1) as f:
        for args in probes():
            q=trial(profile(*args))
            q['key']=args;q['score']=score(q)
            f.write(json.dumps(q)+'\n');table.append(q)
    print(len(table),Counter(x['rc'] for x in table))
    for q in sorted(table,key=score,reverse=True)[:10]:print(q['key'],len(q['hit']),q['steps'],sum(q['diversity'].values()),q['score'])
if __name__=='__main__' and 'scan' in sys.argv:scan()
def tuned(seed,change=0,extent=8):
    v=profile(seed,sorted({i for i,j in words()}),change)
    v[292,200]=-1.
    for j in range(3):
        v[117,2480+4*j]=extent
        v[117,2448+4*j]=float(extent)
    return v
def retest():
    best=[]
    with (r/'search-tuned.jsonl').open('w',buffering=1) as out:
        for seed,ch in itertools.product([*range(0,16),23,32,64],[0,3,7,15]):
            q=trial(tuned(seed,ch));q['key']=[seed,ch];q['score']=score(q)
            out.write(json.dumps(q)+'\n');best.append(q)
    print('accepted',sum(score(q)>0 for q in best),'issues',Counter(q['log'].splitlines()[0].split(' (')[0] for q in best if q['rc']).most_common(4))
    for q in sorted(best,key=score,reverse=True)[:6]:print(q['key'],len(q.get('hit',[])),q['score'],q.get('steps'),q.get('diversity'))
if __name__=='__main__' and 'tuned' in sys.argv:retest()
def safev(seed,ch,origin):
    q=tuned(seed,ch)
    q[116,8]=q[116,12]=0.03125
    q[292,200]=float(origin)
    return q
def fullscan():
    with (r/'search-grid.jsonl').open('w',buffering=1) as out:
        for ch in [(13,0,-1),(13,3,-1),(7,3,-4),(7,3,-16),(7,0,-4),(5,0,-1),(9,3,-8),(12,3,-4),(2,0,-8),(1,0,-1)]:
            try:q=trial(safev(*ch),1024)
            except sp.TimeoutExpired:q={'rc':-1,'log':'timeout'}
            q['key']=ch;out.write(json.dumps(q)+'\n')
            print(ch,q['rc'],q['log'].splitlines()[0],len(q.get('hit',[])),sum(q.get('diversity',{}).values()),q.get('invalid'),flush=True)
if __name__=='__main__' and 'grid' in sys.argv:fullscan()
