"""Check the actual bit pattern leaving every reached lookup before later code."""
from prefix_admit import *
from ssa_masks import GraphSSA
import coeff_scan
cross=dest/'outgoing';cross.mkdir(exist_ok=True)
samples=['lit-eight','lit-uniform','lit-once','lit-nine','lit-other','lit-uneven','lit-two','early-uneven','late-uneven']
def observe(name):
    src=revised(name)
    src=sibling.subst(src,'static int run(Inputs &in,U watch){',r'''static U filter[2048],identity[2048];
static void readFilter(){
    FILE *file=fopen(getenv("TRACE_RULES"),"r");assert(file);
    U head,from,user;
    while(fscanf(file,"%u%u%u",&head,&from,&user)==3){
        assert(from<2048 && !filter[from] && user>0 && user<104096);
        filter[from]=user;identity[from]=head;
    }
    assert(feof(file));fclose(file);
}
static int run(Inputs &in,U watch){''')
    src=sibling.subst(src,'    Inputs in(argv[2],atoi(argv[3]));','    readFilter(); Inputs in(argv[2],atoi(argv[3]));')
    return sibling.subst(src,'                incoming[n++]=regs[d[1+j*2]][lane];',r'''                incoming[n++]=regs[d[1+j*2]][lane];
                if(filter[prior[lane]] && filter[prior[lane]]==ops[ip].k)
                    fprintf(stderr,"outgoing %u %u %u %u\n",grp,lane,identity[prior[lane]],U(incoming[n-1]));''')
def filters(h):
    a=GraphSSA(h);b=GraphSSA(code=(art/(h+'-all.ssa')).read_text())
    prev=[];post=[]
    for i,k in enumerate(sites(h)):
        head='b'+str(k);_,_,edge,_=a.br[head]
        to=a.br[edge][1];v=a.phi(a.body[head][2])[head]
        user,=[q for q in a.body[to] if a.d[q][1]=='phi' and a.phi(q).get(edge)==v]
        at='b'+str(int(edge[1:])+3*(1+i))
        merged,=b.body[at]
        assert b.phi(user)[at]==merged and b.br[at][1]==b.at[user]
        prev.append([k,int(edge[1:]),int(user[1:])])
        post.append([k,int(at[1:]),int(user[1:])])
    return prev,post
def locations(h,version):return base/f'{h}-{version}.edges'
def build(mode):
    for name in ('walk','walk8'):
        f=base/(name+'-edges.cpp')
        if mode=='run':
            f.write_text(observe(name))
            sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',cpu.home,'-I',cpu.dest,f,'-o',f.with_suffix('')],check=True)
        assert f.read_text()==observe(name)
    mapped=[]
    for h in hashes():
        for version,ids in zip(('stock','all'),filters(h)):
            file=locations(h,version)
            src=''.join(' '.join(map(str,z))+'\n' for z in ids)
            if mode=='run':file.write_text(src)
            assert file.read_text()==src
            mapped.append([h,version,sha(file),len(ids)])
    summary(mode,'outgoing/filters','hash version digest sites',mapped)
def result(mode,h,label,version,reference=None):
    d=reference or split('audit',h,label,1,version)
    home=cpu.home if version=='stock' else base
    q=cross/(h[:4]+'-'+label+'-'+version+'-edges')
    exe=base/('walk8-edges' if sibling.layout(h)==8 else 'walk-edges')
    rules=locations(h,version)
    cfg=d/'input.cfg'
    args=[exe,home/(h+'.ops'),home/(h+'.slots'),'7','1',q,'0',d/'control']
    ids={str(f):sha(f) for f in [*args[:3],args[-1],rules,cfg]}
    if mode=='run' and not q.exists():
        q.mkdir()
        env=dict(os.environ,DEEP_CFG=str(cfg),TRACE_RULES=str(rules))
        for k in ('WALK','MASK_OWN','OWN_INNER','DIM_LANE'):env.pop(k,None)
        with (q/'cpu.log').open('w') as err,(q/'cpu.csv').open('w') as out:
            rc=sp.run(args,env=env,stdout=out,stderr=err,timeout=45).returncode
        (q/'run.json').write_text(json.dumps(dict(args=list(map(str,args)),inputs=ids,rc=rc),indent=1))
    assert json.loads((q/'run.json').read_text())==dict(args=list(map(str,args)),inputs=ids,rc=0)
    for k in ('cpu.csv','ref-290.bin','ref-292.bin','ref-294.bin'):assert sha(d/k)==sha(q/k)
    data=defaultdict(list)
    for g,l,k,z in nad.lines(q,'outgoing'):
        assert g==0 and 0<=l<32 and k in sites(h)
        data[l,k].append(z)
    return dict(data)
def measure(mode):
    dataset=[];witness=[]
    for h in hashes():
        raw={}
        for label in samples:
            left,right=[result(mode,h,label,version) for version in ['stock','all']]
            assert left==right,(h,label)
            v=visits(split('audit',h,label,1,'stock'))
            for k in sites(h):
                words=[word for (lane,index),seq in left.items() if index==k for word in seq]
                assert len(words)==v[k+1]
                dataset.append([h,label,k,len(words),len(set(words)),' '.join(hex(z) for z in sorted(set(words)))])
            raw[label]=left
        for orig,mod in [('lit-uniform','lit-eight'),('lit-uniform','lit-once'),('lit-nine','lit-other'),('lit-once','lit-nine')]:
            a=raw[orig];b=raw[mod]
            assert a.keys()==b.keys() and all(len(a[k])==len(b[k]) for k in a)
            for k in sites(h):
                pairs=[(x,y) for key in a if key[1]==k for x,y in zip(a[key],b[key])]
                if not pairs:continue
                witness.append([h,k,sites(h)[k],orig,mod,len(pairs),sum(x!=y for x,y in pairs)])
        print(h[:4],sum(sum(map(len,w.values())) for w in raw.values()),flush=True)
    summary(mode,'outgoing/values','hash case block count distinct words',dataset)
    summary(mode,'outgoing/witness','hash block first before after count changed',witness)
    print('words',sum(v[3] for v in dataset),'reached',len({tuple(v[:2]) for v in witness}))
    print('changes',Counter((v[2],v[3],v[4],v[-1]) for v in witness))
if __name__=='__main__':
    for action in sys.argv[2:]:{'build':build,'measure':measure}[action](sys.argv[1])
