"""Test whether a native-to-AIR sync count discrepancy responds to unrolling."""
from pathlib import Path
import sys,re
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/s/'scripts') for s in ['msc','air']]
from lock_bench import names,d,execute
from passes import write
def build():
    for n in names:
        for v in ['v0','v2']:
            src=str(d/f'large_{n}_{v}')
            text=Path(src+'-typed.original.ll').read_text()
            labels={m[1]:m.start() for m in re.finditer(r'^(\d+):',text,re.M)}
            backs=[m for m in re.finditer(r'^  br i1 %\d+, label %(\d+), label %(\d+)$',text,re.M)
                   if labels[m[1]]<m.start()<labels[m[2]]]
            assert len(backs)==1 and '!llvm.loop' not in text
            write(src,src+'_loopref','verify',text)
            i=backs[0].end()
            q=max(map(int,re.findall(r'^!(\d+) =',text,re.M)))+1
            text=text[:i]+f', !llvm.loop !{q}'+text[i:]+f'\n!{q} = distinct !{{!{q}, !{q+1}}}\n!{q+1} = !{{!"llvm.loop.unroll.disable"}}\n'
            write(src,src+'_nounroll','verify',text)
            assert 'llvm.loop.unroll.disable' in Path(src+'_nounroll.ll').read_text()
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:execute('lock-unroll',names,['v0_loopref','v0_nounroll','v2_loopref','v2_nounroll'])
