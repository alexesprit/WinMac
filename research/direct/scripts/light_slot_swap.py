"""Compile-only controls. Deliberately incompatible binding permutations are never dispatched."""
from light_slots import *
class Reverse(Slots):
    bit=3
    def render(self):
        text=super().render()
        for i in range(4):
            old=f'!{11+i} = !{{i32 {5+i}, !"air.sampler", !"air.location_index", i32 {i},'
            new=old.rsplit(' ',1)[0]+f' {i^self.bit},'
            need(text.count(old)==1)
            text=text.replace(old,new)
        return text
class Low(Reverse):bit=1
class High(Reverse):bit=2
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    generate(task,[('xor3',Reverse),('xor1',Low),('xor2',High)],'permutes')
