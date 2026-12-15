"""Exercise the earlier equality-terminated selection. Use a private copy of
the existing nested-walk function with only configuration and output changed."""
from coeff_cases import *
import nested_admit as prior
import nested_cpu as early
from types import FunctionType
loc=results/'early';loc.mkdir(exist_ok=True)
targets={'off':(8,0,True),'zero':(0,0,False),'first':(1,1,False),'two':(2,3,False),
         'three':(3,3,False),'four':(4,3,False),'five':(5,3,False),'eight':(8,3,False),
         'uniform':(8,-1,False),'nine':(9,1,False),'once':(8,1,False),'other':(9,0,False),
         'long':(28,3,False),'uneven':((2,3,5,6,8,11,16,24),3,False)}
def inputs(label):
    cfg=early.fixture_early('lit-shift')
    count,row,bypass=targets[label]
    for i in range(24):
        c=count if isinstance(count,int) else count[i%len(count)]
        cfg.extend([(0,73,i*128+6,3<<30|int(not bypass)<<24,1),(0,73,i*128+15,c<<24,1)])
        for j in range(8):cfg.append(buf(73,512*i+160+32*j+12,.5 if j==row else 1.))
    return cfg
def where_early(label,n,mode):return loc/f'{label}-{n}-{mode}'
def launch(label,n,mode,way):
    fn=FunctionType(early.run.__code__,dict(vars(early),where=where_early,fixture_early=inputs))
    return fn(label,n,mode,way)
def probe(n,way,keys):
    for label in keys:
        d=where_early(label,n,'stock')
        status=launch(label,n,'stock',way)
        if status:
            print(label,status,(d/'cpu.log').read_text().splitlines()[-1][:110],flush=True);continue
        stats={int(q['block']):int(q['hits']) for q in csv.DictReader((d/'cpu.csv').open())}
        print(label,*[stats[b] for b in [494,495,496,498,503,516,1134]],sha(d/'ref-292.bin')[:10],flush=True)
if __name__=='__main__':probe(int(sys.argv[2]),sys.argv[1],sys.argv[3:] or targets)
