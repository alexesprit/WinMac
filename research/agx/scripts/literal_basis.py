"""Recover a possible immediate encoding with a single template, then freeze it."""
from literal_probe import *
seed=0x24861357
def from_case(op,v):return pp.info(cases/(label(op,v)+'.obj'))
def basis():
    for i in range(32):yield 'mov',seed^(1<<i)
def derive(task):
    ref=from_case('mov',seed)['main']
    start=16
    assert ref[start:start+2]==bytes.fromhex('1cd7')
    data=[];mapping=[]
    for i,(o,v) in enumerate(basis()):
        w=from_case(o,v)['main']
        assert len(ref)==len(w)
        delta=int.from_bytes(w,'little')^int.from_bytes(ref,'little')
        pos=[k-start*8 for k in range(len(w)*8) if delta>>k&1]
        print(i,pos,w[start:start+8].hex())
        data.append([i,hex(v),json.dumps(pos),w[start:start+8].hex(),digest(w)])
        mapping.append(pos)
    save(reports/'mapping.csv','source_bit value positions window main',data,task)
    return mapping
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    process(task,'basis',basis());derive(task)
