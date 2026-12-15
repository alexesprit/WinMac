"""Use the direct RT operation implementations with the synthetic 16-byte indirect ABI."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
import rt_air
from rt_air import *
b=root/'rt/artifacts/water'
layout_sig='view table in word 0, sampler table in word 1, root pointer at byte 0\n'
class Synth(RT):
    def __init__(self,text,layout):
        Backend.__init__(self,text,'indirect')
        need(layout==layout_sig and self.threads==(32,1,1) and self.size==16 and self.words==0)
        self.ns=0;self.tile=False;self.records={};self.fields=collections.defaultdict(set)
        self.pre.extend(map(texdef,[SAMPLER,image(2),image(4),image(7),image(2,True),image(7,True),CUBE]))
        self.entry=f'define void @main({H} %heap, {H} %root, {S} %group, i32 %tid, i32 %simd, {H} %samplers, i16 %quad) {{'
        for row in self.rows:
            if row[2:3]==['extract']:self.fields[row[3]].add(int(row[4]))
if __name__=='__main__':
    rt_air.a=b
    for count in (1,2,4,8,16,32):
        for kind in ['stock','width']:
            n=f'd{count}-{kind}'
            (b/(n+'.layout')).write_text(layout_sig)
            rt_air.generate(n,implementation=Synth,suffix='-direct')
