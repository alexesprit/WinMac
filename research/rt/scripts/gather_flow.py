"""Add host mask counters to the validated interpreter without changing any step."""
from whole_code import *
import hashlib
out=a.parent/'flow';log=r.parent/'flow'
for z in (out,log):z.mkdir(exist_ok=True)
def stem(h,m):return h[:4]+'-'+str(m)
def prior(h,m):return h[:4]+'-'+('full' if m<2 else 'frozen')+str(m)
def build_flow():
    src=(root/'rt/src/whole_cpu.cpp').read_text()
    def edit(x,y):
        nonlocal src
        assert src.count(x)==1
        src=src.replace(x,y)
    edit('static std::vector<Ins> ops;', 'static std::vector<Ins> ops;\nstatic U pop[1024][33];')
    first='        for(ip=blocks[block];ip+1<blocks[block+1];ip++){'
    edit(first,'        pop[block][__builtin_popcount(mask)]++;\n'+first)
    edit('    if(bad)return 2;',r'''    if(bad)return 2;
    assert(argc==7);
    FILE *hist=fopen(argv[6],"w");assert(hist);
    for(U b=0;b<blockCount;b++){
        for(U k=1;k<=32;k++)fprintf(hist,"%s%u",k==1?"":",",pop[b][k]);
        fputc('\n',hist);
    }
    assert(!fclose(hist));''')
    edit('argc>6?atoi(argv[6]):0','0')
    (out/'flow.cpp').write_text(src)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',a,'-I',root/'rt/src',out/'flow.cpp','-o',out/'flow'],check=True)
def check_one(h,m,mode):
    src=prior(h,m);name=stem(h,m);hist=log/(name+'-hist.csv')
    err=log/(name+'.log');csvpath=log/(name+'.csv')
    if mode=='run' and not hist.is_file():
        with err.open('wb') as e,csvpath.open('wb') as f:
            sp.run([out/'flow',a/(h+'.ops'),a/(h+'.slots'),str(m),'1024','-',hist],stdout=f,stderr=e,check=True)
    assert (r/(src+'.csv')).read_bytes()==csvpath.read_bytes()
    assert (r/(src+'.txt')).read_text().endswith(err.read_text())
    vals=list(csv.DictReader(csvpath.open()));counts=list(csv.reader(hist.open()))
    assert len(vals)==len(counts)==232
    yield from group(h,m,counts,vals)
def group(h,m,counts,vals):
    blob=(a/(h+'.ops')).read_bytes();b,n,t=struct.unpack_from('<3I',blob)
    assert b==232 and len(blob)==4*(3+b+t+70+n*12)
    offsets=list(struct.unpack_from('<232I',blob,12))+[n]
    seq=list(struct.iter_unpack('<12I',blob[-n*48:]))
    total=0
    for i,(cnt,q) in enumerate(zip(counts,vals)):
        assert len(cnt)==32 and i==int(q['block'])
        c=list(map(int,cnt))
        lanes=sum(k*t for k,t in enumerate(c,1));visits=sum(c)
        assert lanes==int(q['hits'])
        items=seq[offsets[i]:offsets[i+1]]
        assert ops[items[-1][0]] in ('jump','cond','ret')
        calls=Counter(ops[x[0]] for x in items[:-1] if ops[x[0]]!='phi')
        steps=sum(calls.values())
        total+=steps*lanes
        tex=sum(calls[t] for t in ('tex','store','sample','compare','gather'))
        yield (h,m,i,visits,lanes,c[-1],sum(c[:4]),round(lanes/(32*visits),6) if visits else 0,
                steps,steps*visits,steps*lanes,tex,tex*visits,tex*lanes,calls['raw'],calls['raw']*visits,
                calls['fm'],calls['select'],calls['first'])
    assert 'steps='+str(total)+' ' in (log/(stem(h,m)+'.log')).read_text()
def write(file,header,rows,mode):
    path=log/file
    items=[list(map(str,x)) for x in [header.split()]+rows]
    if mode=='audit':assert list(csv.reader(path.open()))==items
    else:
        with path.open('w') as f:csv.writer(f).writerows(items)
def run(mode):
    if mode=='run':build_flow()
    results=[];summary=[]
    for h in [g,other]:
        for m in [0,1,2,3,4,5]:
            b=list(check_one(h,m,mode))
            results.extend(b)
            total=lambda j:sum(v[j] for v in b)
            summary.append((h,m,total(10),total(9),round(total(10)/(32*total(9)),5),total(13),total(12),round(total(13)/(32*total(12)),5),total(15)))
            print(h[:4],m,summary[-1][2:],flush=True)
    write('blocks.csv','hash mode block visits lanes full sparse fraction steps wave_steps lane_steps textures wave_tex lane_tex raw wave_raw mul selects first',results,mode)
    write('summary.csv','hash mode lane_steps wave_steps step_fraction lane_tex wave_tex tex_fraction wave_raw',summary,mode)
if __name__=='__main__':run(sys.argv[1])
