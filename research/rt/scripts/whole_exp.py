"""Change just three DX exp2 functions in the CPU shadow interpreter.
Use a measured exact argument -> result table. Unseen inputs retain host exp2f.
"""
from whole_audit import *
def make():
    src=(root/'rt/src/whole_cpu.cpp').read_text()
    src=src.replace('static W regs','''static std::map<U,U> seenInput,replacements;
static unsigned hitsArg,changes;
static W regs''').replace('case OP_unary:out=word(unary(f,d[1]));break;', '''case OP_unary:
            out=word(unary(f,d[1]));
            if(k==15211 || k==15213 || k==15215) {
                assert(d[1]==21);++seenInput[a];
                if(auto it=replacements.find(a);it!=replacements.end()){
                    hitsArg++;changes+=it->second!=out;out=it->second;
                }
            }
            break;''')
    src=src.replace('    assert(argc>=6);','''    assert(argc==8);FILE *lookup=fopen(argv[7],"rb");assert(lookup);
    U x,y;while(fread(&x,4,1,lookup)){
        assert(fread(&y,4,1,lookup));assert(replacements.emplace(x,y).second);
    }
    fclose(lookup);''').replace('    if(bad)return 2;', '''    FILE *summary=fopen((std::string(argv[5])+"/args.csv").c_str(),"w");assert(summary);
    fprintf(summary,"word,count\\n");for(auto [value,n]:seenInput)fprintf(summary,"%u,%u\\n",value,n);
    fclose(summary);fprintf(stderr,"hits %u changes %u\\n",hitsArg,changes);
    if(bad)return 2;''')
    (a/'shadow.cpp').write_text(src)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',root/'rt/src','-I',a,a/'shadow.cpp','-o',a/'shadow'],check=True)
def traced():
    values=read(r/'weights-values.csv');seen={}
    for i,row in enumerate(values):
        if int(row['key']) not in [15211,15213,15215]:continue
        src=values[i-3]
        assert all(row[k]==src[k] for k in ['lane','mode','step']) and src['cpu']==src['gpu']
        x,y=int(src['gpu']),int(row['gpu'])
        assert seen.setdefault(x,y)==y
    assert len(seen)==54
    (a/'traced.bin').write_bytes(b''.join(struct.pack('<II',x,y) for x,y in seen.items()))
def run(label):
    for mode in (2,3,4,5):
        path=a/(label+'-'+str(mode));path.mkdir(exist_ok=True)
        with (path/'host.csv').open('w') as out,(path/'host.log').open('w') as log:
            sp.run([a/'shadow',a/(g+'.ops'),a/(g+'.slots'),str(mode),'1024',path,'0',a/(label+'.bin')],stdout=out,stderr=log,check=True)
        assert read(path/'host.csv')==read(r/f'active-776d-{mode}.csv')
def compare(label):
    used=set()
    with (r/(label+'.csv')).open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow('mode slot calls hits changes unique different nonfinite over_1e4 max_relative max_abs cpu gpu'.split())
        for mode in (2,3,4,5):
            path=a/(label+'-'+str(mode));hist=read(path/'args.csv')
            cnt=sum(int(q['count']) for q in hist);used.update(int(q['word']) for q in hist)
            hits,changes=map(int,re.search(r'hits (\d+) changes (\d+)',(path/'host.log').read_text()).groups())
            for slot in range(281,291):
                actual=r/f'active-776d-{mode}'/f'gpu-0-{slot}.bin'
                ref=path/f'ref-{slot}.bin'
                stats=errors(ref.read_bytes(),actual.read_bytes())
                w.writerow([mode,slot,cnt,hits,changes,len(hist),*stats,sha(ref),sha(actual)])
                if slot==287:print(label,mode,cnt,hits,changes,len(hist),stats,flush=True)
    print('total unique',len(used))
    return used
if __name__=='__main__':
    if 'build' in sys.argv:make();traced()
    if 'run' in sys.argv:run(sys.argv[-1])
    if 'audit' in sys.argv:compare(sys.argv[-1])
