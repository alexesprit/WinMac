"""Cross-check the last ownership predicate and original traversal independently.
Vary input positions. Each lane follows real SSA to a cell in the synthetic table.
"""
from typed_cases import *
import itertools
def make_alt():
    s=(space/'cpu.cpp').read_text()
    # Leave the original reduction and all other broadcast sites intact unless
    # the second run is explicitly selected. Inspect the chosen bit before branch.
    assert s.count('case OP_first32:')==1 and s.count('case OP_bor:')==1
    s=s.replace('case OP_bor:{','case OP_bor:{\n            if(own && (k==78399 || k==78401)){out=a;break;}')
    s=s.replace('case OP_first32:', 'case OP_first32:if(own && k==78440){out=a;break;}')
    s=s.replace('static void step(','''static bool own=false;
static U selected[256][32],taken[256][32],probes[256][32];
static void step(''')
    s=s.replace('    }'+'\n}\n// Structured paths','''    }
    if(k==78294){
        assert(out<32768 && !(out%8));selected[grp][lane]=U(out)/8;
    }
    if(k==78448){
        probes[grp][lane]++;
        if(out){
            U pos=regs[78441][lane];
            U &prior=taken[grp][lane];
            assert(pos>=8 && pos<32 && (1u<<pos)>prior);
            prior|=1u<<pos;
        }
    }
}
// Structured paths''')
    s=s.replace('    assert(argc>=6);','    own=getenv("MASK_OWN")!=nullptr;\n    assert(argc>=6);')
    s=s.replace('    if(bad)return 2;', '''    if(bad)return 2;
    for(U i=0;i<n;i++)for(U l=0;l<32;l++)
        fprintf(stderr,"cell %u %u %u %u %u\\\\n",i,l,selected[i][l],taken[i][l],probes[i][l]);''').replace('%u\\\\n",i,l,selected','%u\\n",i,l,selected')
    assert all(x in s for x in ['static bool own','taken[grp]','own=getenv','"cell '])
    (space/'lanes.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,space/'lanes.cpp','-o',space/'lanes'],check=True)

def trial(name,items,n,own=False):
    d=save/name;d.mkdir(exist_ok=True)
    cfg=d/'input.cfg';cfg.write_text(''.join(' '.join(map(str,line))+'\n' for line in items))
    env=dict(os.environ,DEEP_CFG=str(cfg),WALK='1')
    if own:env['MASK_OWN']='1'
    else:env.pop('MASK_OWN',None)
    args=[space/'lanes',space/(focus+'.ops'),space/(focus+'.slots'),'7',str(n),d,'0']
    with (d/'cpu.csv').open('w') as log,(d/'cpu.log').open('w') as err:
        z=sp.run(args,env=env,stdout=log,stderr=err,timeout=180)
    (d/'cpu.json').write_text(json.dumps(dict(args=list(map(str,args)),own=own,status=z.returncode,hashes=[sha(f) for f in args[:3]],config=sha(cfg))))
    return z.returncode
def cells(d):
    return [tuple(map(int,l.split()[1:])) for l in (d/'cpu.log').read_text().splitlines() if l.startswith('cell ')]
def items7(xs,table,records,dim=8,width=32):
    assert 0<len(xs)<=32 and 32%len(xs)==0
    a=recipe7(range(records),True)
    a.extend([(0,65,443,dim,1),buf(65,1784,width)])
    a.extend(buf(73,512*i+88,1+i/8.) for i in range(records))
    a.extend(buf(93,x*12+4,xs[x%len(xs)]) for x in range(128))
    a.extend((1,89,i*8,v<<8,1) for i,v in sorted(table.items()))
    return a
def search():
    xs=[(j+.5)/8 for j in range(64) if not (.5< (j+.5)/8 <1.5)]
    # Sample a range of positions, two groups of 32 if necessary.
    for w in [32,20,48,64]:
        for i in [0,16]:
            pos=xs[i:i+32]
            t=f'cells-{w}-{i}'
            status=trial(t,items7(pos,{k:1 for k in range(4096)},1,width=w),1)
            data=cells(save/t)
            print(t,status,len(set(z[2] for z in data)))
            if status==0:
                with (save/t/'map.csv').open('w') as f:
                    out=csv.writer(f);out.writerow(['x','index']);out.writerows(zip(pos,[z[2] for z in data]))
            else:print([z for z in (save/t/'cpu.log').read_text().splitlines() if z.startswith('group')][:3])
if __name__=='__main__':
    if 'build' in sys.argv:make_alt()
    if 'search' in sys.argv:search()
