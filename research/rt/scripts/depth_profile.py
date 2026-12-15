"""Controlled depth distributions on the unmodified synthetic Gather graphs."""
import math
from defer_volume import *
samples=tmp.parent/'depth';stats=result.parent/'depth'
for folder in samples,stats:folder.mkdir(exist_ok=True)
# Label, synthetic shading mode, distance, scale, log argument slope.
profiles={
    'base':(3,1,0,0),'empty':(0,1,1,1),'short':(3,1,.9375,1),
    'mid':(3,1,.5,1),'long':(3,16,.75,1),
    'b0':(1,4,.75,1),'b1':(2,1,.75,1),'b2':(2,4,.5,2),
    'b3':(3,4,.5,2),'b4':(4,8,.5,2),'b5':(5,8,.5,2),
    'edge':(3,1,1,1),'near':(3,64,1,1),'far':(3,256,1,1),
    'curve':(3,32,.25,7),'curve2':(4,16,.25,7)}
extra={'high':(3,.25,1,1),'high2':(3,.18,1,1),'full':(3,.125,1,1),
       'mix':(4,.25,1,1),'mid2':(3,.3125,.75,1),'units':(2,.375,1,1),
       'short2':(3,.1875,.875,1),'tiny':(3,.125,.96875,1)}
allcases=profiles|extra
def index(h):
    p=Program(h)
    stores=[k for k,q in p.d.items() if q[2:3]==['dx.op.textureStore.f32'] and q[7].startswith('v')]
    assert [p.at[k] for k in stores]==['b209','b209','b221','b221']
    first,last=[int(k[1:]) for k in stores[1::2]]
    assert last-first==205
    return first-16039
def build():
    source=(root/'rt/src/whole_cpu.cpp').read_text()
    def edit(before,after):
        nonlocal source
        assert source.count(before)==1;source=source.replace(before,after)
    edit('static U bad=0,','static U drift;\nstatic U bad=0,')
    edit('    // Host-only adverse',r'''    assert(argc==10);
    drift=atoi(argv[9]);assert(drift==0 || drift==2);
    in.buf.at(24)[576/4]=word(strtof(argv[6],nullptr));
    in.buf.at(24)[592/4]=word(strtof(argv[7],nullptr));
    in.buf.at(24)[596/4]=word(strtof(argv[8],nullptr));
    printf("group,lane,x,y,loop,first,end,cutoff\n");
    // Host-only adverse''')
    edit('argc>6?atoi(argv[6]):0','0')
    edit('                ++perSlot[idx];',r'''                ++perSlot[idx];
                if(idx==283){
                    assert(k==16039+drift || k==16244+drift);
                    bool later=k==16244+drift;
                    U start=regs[(later?16166:15983)+drift][lane];
                    U end=later?68:U(regs[15984+drift][lane]);
                    S cutoff=later?S(regs[16198+drift][lane]):S(end-1);
                    assert(start<end && end<=68 && start<=wordAt(3) && wordAt(3)<end);
                    if(wordAt(3)==start)
                        printf("%u,%u,%u,%u,%u,%u,%u,%d\n",grp,lane,b,wordAt(2),later,start,end,cutoff);
                }''')
    x=source.index('    unsigned visited=');y=source.index('    if(bad)return 2;',x)
    source=source[:x]+r'''    assert(!bad && !nondistinct && perSlot[283]==perSlot[284]);
    fprintf(stderr,"groups %u writes %u steps %u\n",grp,perSlot[283],invocations);
'''+source[y:]
    (samples/'observe.cpp').write_text(source)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',a,'-I',root/'rt/src',samples/'observe.cpp','-o',samples/'observe'],check=True)
def key(h,case,n):return h[:4]+'-'+case+'-'+str(n)
def cpu(h,case,n,mode):
    m,d,s,b=allcases[case]
    assert min(d,s,b)>=0 and d>0 and s*math.log2(1+b)<=1
    base=key(h,case,n);dest=stats/(base+'.csv');log=stats/(base+'.log')
    if mode=='run' and not dest.exists():
        cmd=[samples/'observe',a/(h+'.ops'),a/(h+'.slots'),m,n,'-',d,s,b,index(h)]
        with dest.open('w') as f,log.open('w') as e:sp.run(list(map(str,cmd)),check=True,stdout=f,stderr=e)
    it=read(dest)
    obs=[tuple(map(int,row.values())) for row in it]
    counts=[Counter(),Counter()]
    owners={};cover=Counter();last={};overlap=0
    for j,l,x,y,loop,lo,hi,cut in obs:
        assert 0<=lo<hi<=68 and x<85 and y<42 and j<n
        assert (l%8+8*(j%32),l//8+4*(j//32))==(x*3+2,y*3+2)
        assert owners.setdefault((x,y),(j,l))==(j,l)
        counts[loop][lo,hi,cut]+=1
        for z in range(lo,hi):cover[x,y,z]+=1
        if loop:
            assert hi==68 and (x,y) not in last
            last[x,y]=lo
    issued=sum(cover.values())
    assert log.read_text().startswith(f'groups {n} writes {issued} steps ')
    prefix=sum((hi-lo)*num for (lo,hi,cut),num in counts[0].items())
    starts=Counter(last.values())
    return [h,case,n,m,d,s,b,issued,prefix,issued-prefix,len(owners),len(last),len(starts),min(starts,default=-1),max(starts,default=-1),starts[0],len(counts[1]),issued-len(cover)]
def batch(mode,h,n,labels):
    data=[cpu(h,k,n,mode) for k in labels]
    for row in data:print(row[1],*row[7:],flush=True)
    path=stats/f'{h[:4]}-{n}-summary.csv'
    hdr='hash profile groups mode distance scale slope stores early late writers late_writers starts min max zero pairs repeat'.split()
    if mode=='audit':
        assert [list(map(str,v)) for v in data]==[list(q.values()) for q in read(path)]
    else:
        with path.open('w') as f:csv.writer(f).writerows([hdr]+data)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:batch(sys.argv[1],{q[:4]:q for q in (g,other)}[sys.argv[2]],int(sys.argv[3]),sys.argv[4:] or profiles)
