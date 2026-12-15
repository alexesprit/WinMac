"""Project the 776d exp2 correction onto other programs without refitting it."""
from family_device import *
expdir=fa/'exp';expstats=fr/'exp'
for p in expdir,expstats:p.mkdir(exist_ok=True)
def sites(h):
    p=Program(h);by=defaultdict(list)
    for k,q in p.d.items():
        if q[2:3]==['dx.op.unary.f32'] and p.lit(q[3])==21:by[p.at[k]].append(k)
    targets=[v for v in by.values() if len(v)==3][-1]
    for t in targets:
        assert any(q[:3]==['float','bin','Sub'] and q[4]==t for q in p.d.values())
    return [int(t[1:]) for t in targets]
def code():
    s=model.checked()
    s=model.replace(s,'static W regs','''static std::map<U,U> lookup,record;
static U traced[3],hitsArg,changes;
static W regs''')
    s=model.replace(s,'case OP_unary:out=word(unary(f,d[1]));break;',r'''case OP_unary:
            out=word(unary(f,d[1]));
            if(k==traced[0] || k==traced[1] || k==traced[2]){
                assert(d[1]==21);++record[a];
                if(auto it=lookup.find(a);it!=lookup.end()){
                    ++hitsArg;changes+=out!=it->second;out=it->second;
                }
            }break;''')
    s=model.replace(s,'    assert(argc==16);',r'''    assert(argc==20);
    for(U i=0;i<3;i++)traced[i]=atoi(argv[16+i]);
    FILE *map=fopen(argv[19],"rb");assert(map);
    U key,result;while(fread(&key,4,1,map)){
        assert(fread(&result,4,1,map));assert(lookup.emplace(key,result).second);
    }
    fclose(map);''')
    return model.replace(s,'    if(bad)return 2;',r'''    FILE *out=fopen((std::string(argv[5])+"/hist.csv").c_str(),"w");assert(out);
    fprintf(out,"arg,count\n");for(auto [value,n]:record)fprintf(out,"%u,%u\n",value,n);
    fclose(out);fprintf(stderr,"hits %u changes %u\n",hitsArg,changes);
    if(bad)return 2;''')
def build():
    p=expdir/'shadow.cpp';p.write_text(code())
    sp.run(['xcrun','clang++','-ffp-contract=off','-std=c++17','-O3','-I',model.fm,p,'-o',expdir/'shadow'],check=True)
def part(tag,h,mask,table,observed,mode):
    key='wide-'+model.casekey(h,'short',mask,1024)
    parent=model.rm/key;dest=expdir/tag
    cfg=json.loads((parent/'meta.json').read_text())
    assert cfg['code']==0
    cmd=cfg['cmd'];cmd[0]=str(expdir/'shadow');cmd[5]=str(dest)
    targets=sites(h)
    cmd.extend(map(str,[*targets,table]))
    if mode=='run' and not dest.exists():
        dest.mkdir()
        with (dest/'events.csv').open('w') as f,(dest/'log').open('w') as e:
            sp.run(cmd,env=dict(os.environ,**cfg['env']),stdout=f,stderr=e,timeout=120,check=True)
    assert sha(parent/'events.csv')==sha(dest/'events.csv')
    assert (dest/'log').read_text().startswith((parent/'cpu.log').read_text())
    hits,changes=map(int,one((dest/'log').read_text(),r'hits (\d+) changes (\d+)'))
    hist={int(t['arg']):int(t['count']) for t in read(dest/'hist.csv')}
    assert sum(n for x,n in hist.items() if x in observed)==hits
    meta=json.loads((fr/tag/'meta.json').read_text())
    d=meta['kinds'].index('msc')
    parts=[]
    for slot,old in enumerate(read(fr/tag/'host.csv'),281):
        gpu=fa/tag/f'gpu-{d}-{slot}.bin';ref=dest/f'ref-{slot}.bin'
        assert sha(gpu)==old['msc']
        out=errors(ref.read_bytes(),gpu.read_bytes())
        parts.append([tag,slot,*targets,len(hist),sum(hist.values()),hits,changes,old['over_1e4'],*out,sha(ref),sha(gpu)])
    print(tag,len(hist),sum(hist.values()),hits,changes,parts[6][9:15],flush=True)
    return parts,hist
def compare(mode):
    table=a/'observed.bin';observed=dict(struct.iter_unpack('<II',table.read_bytes()))
    assert observed=={int(x['arg']):int(x['gpu']) for x in read(r/'exp/exp.csv')} and len(observed)==5496
    assert (expdir/'shadow.cpp').read_text()==code()
    data=[];unseen=Counter()
    for h,case,mask,private in panels():
        panel=f'grid-{h[:4]}-{case}-{mask}-{private}'
        output,hist=part(panel,h,mask,table,observed,mode)
        data.extend(output);unseen.update({k:v for k,v in hist.items() if k not in observed})
    store_table(expstats/'results.csv','tag slot site0 site1 site2 distinct calls hits changed before differing nonfinite over_1e4 max_scaled max_abs host msc',data,mode)
    store_table(expstats/'unseen.csv','arg calls',sorted(unseen.items()),mode)
    print(len(unseen),'unseen inputs')
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:compare(arg)
