"""Experiment on the 7-cycle. Retain one trailing barrier at every legal position."""
from lock_bench import *
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
bar='  call void @air.wg.barrier(i32 2, i32 1)'
names=['@lockstep','@vote1','@vote2']
def variants():
    ref=d/'large_force_v3'
    ll=(d/'large_force_v3-typed.original.ll').read_text()
    lines=ll.splitlines()
    starts=[i for i,s in enumerate(lines) if '= getelementptr [2 x i32],' in s]
    assert len(starts)==7
    assert all(lines[i+2]==bar and all(' = load ' in v for v in lines[i+3:i+5]) and '= or i32' in lines[i+5] for i in starts)
    assert ll.count(bar)==9
    for slots in [2,3]:
        for pos in range(7):
            # 2 slots need exactly one collision on an odd cycle. Put it at
            # pos -> (pos + 1) % 7. 3 slots retain the original assignment.
            colors=[((i-pos-1)%7)%2 for i in range(7)] if slots==2 else [0,1,0,1,0,1,2]
            assert [i for i,c in enumerate(colors) if colors[(i+1)%7]==c]==([pos] if slots==2 else [])
            text=lines[:]
            for k,i in enumerate(starts):
                sym=next(x for x in names if x in lines[i])
                for u in (i,i+3,i+4):
                    assert lines[u].count(sym)==1
                    text[u]=lines[u].replace(sym,names[colors[k]])
            text.insert(starts[pos]+6,bar)
            if slots==2:text=[s for s in text if not s.startswith('@vote2 = ')]
            tag=f's{slots}p{pos}'
            dest=str(d/('large_force_'+tag))
            source='\n'.join(text)+'\n'
            assert source.count(bar)==10
            write(str(ref),dest,'verify',source)
            Path(dest+'.input.ll').write_text(source)
if __name__=='__main__':
    if sys.argv[1]=='build':variants()
    else:
        execute('lock-positions',['force'],['v3','v2']+[f's{n}p{q}' for q in [6,1,4,0,5,3,2] for n in [3,2]])
