"""Extend existing mask study with a wave-uniform traversal choice."""
from pathlib import Path
import subprocess as sp
root=Path(__file__).resolve().parents[1]
a=root/'artifacts'
def original(file):
    return sp.check_output(['git','show','174dd03:tools/metal/msc-probes/rt-study/hot/'+file],text=True)
src=original('mask.metal').replace('uint it=0;', '''if(mode>=6){
            uint all=simd_or(own);
            // Cut divergence in total trip count, but preserve each lane's bit order.
            uint longest=simd_max(popcount(own));
            uint weight=popcount(all);
            bool useLocal = mode==6 ? weight>2*longest :
                            mode==7 ? longest<=4 : (weight>longest+4 && longest<12);
            todo=useLocal ? own : all;
        }
        uint it=0;''')+'\nK(6)\nK(7)\nK(8)\n'
(a/'mask.metal').write_text(src)
s=original('bench.m').replace('ps[6]','ps[9]').replace('i < 6;','i < 9;').replace('k < 6;', 'k < 6;').replace('int j = (k + r) % 6;', 'int j = (int[]){1,2,3,6,7,8}[(k+r)%6];')
s=s.replace('c < 6;', 'c < 9;').replace('r <= 5;', 'r <= 12;')
s=s.replace('0}[(i / 8) % 8]}[c]', '''0}[(i / 8) % 8],
                         (common&1)?x:bit,
                         (i/8)%32==0 ? x : bit,
                         (x & hash32(x) & hash32(x+1))}[c]''')
assert 'c < 9;' in s and 'common&1' in s
(a/'bench.m').write_text(s)
(a/'build').mkdir(exist_ok=True)
sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',a/'bench.m','-o',a/'bench'],check=True)
