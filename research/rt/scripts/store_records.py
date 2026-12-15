"""Observe the actual host-model writer and the transition across depth."""
from column_replay import *
buf=out.parent/'store';evidence=log.parent/'store'
for folder in (buf,evidence):folder.mkdir(exist_ok=True)
def build():
    src=(root/'rt/src/whole_cpu.cpp').read_text()
    anchor='                ++perSlot[idx];'
    assert src.count(anchor)==1
    src=src.replace(anchor,anchor+r'''
                if(idx==283 || idx==284){
                    assert(k==(idx==283?16244:16239));
                    assert(regs[16166][lane]==0 && regs[16198][lane]==0);
                    assert(wordAt(3)<68 && wordAt(3)==regs[16202][lane]);
                    if(idx==283 && wordAt(3)==0){
                        assert(regs[549][lane]==1);
                        printf("%u,%u,%u,%u\n",grp,lane,b,wordAt(2));
                    }
                }''')
    x=src.index('    unsigned visited=');y=src.index('    if(bad)return 2;',x)
    src=src[:x]+'''    assert(!bad && !nondistinct && perSlot[283]==242760 && perSlot[284]==242760);
'''+src[y:]
    (buf/'observer.cpp').write_text(src)
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',a,'-I',root/'rt/src',buf/'observer.cpp','-o',buf/'observer'],check=True)
def owners(m,phase):
    dest=evidence/f'owners-{m}.csv'
    if phase=='run' and not dest.exists():
        with dest.open('w') as f:sp.run([buf/'observer',a/(g+'.ops'),a/(g+'.slots'),str(m),'1024','-'],stdout=f,check=True)
    raw=[tuple(map(int,row)) for row in csv.reader(dest.open())]
    assert len(raw)==3570
    result={(j,l):(x,y) for j,l,x,y in raw}
    assert sorted(result.values())==[(x,y) for x in range(85) for y in range(42)]
    assert all(8*(j%32)+l%8==3*x+2 and 4*(j//32)+l//8==3*y+2 for (j,l),(x,y) in result.items())
    return result
def data(m):
    folder,i=prev(g,m)
    return [(folder/f'gpu-{i}-{k}.bin').read_bytes() for k in (284,283)]
def make(m,phase):
    owner=owners(m,phase)
    orig=data(m)
    stride=86*43*16
    rec=bytearray(48*32768)
    for (tag,l),(x,y) in owner.items():
        addr=(86*y+x)*16
        a0,b0=[p[addr:addr+16] for p in orig]
        assert a0[-4:]==bytes(4) and b0[-4:]==struct.pack('<f',1)
        for j,v in enumerate(orig):
            assert all(v[addr+z*stride:addr+16+z*stride]==v[addr:addr+12]+bytes(4) for z in range(1,68))
        off=48*(32*tag+l)
        rec[off:off+48]=struct.pack('4I',x,y,0,1)+a0+b0
    dest=buf/f'records-{m}.bin'
    if phase=='run':dest.write_bytes(rec)
    assert dest.read_bytes()==rec
    print(m,len(owner),sha(dest)[:12],Counter(Counter(j for j,l in owner).values()))
if __name__=='__main__':
    if sys.argv[1]=='run':build()
    for m in [0,3]:make(m,sys.argv[1])
