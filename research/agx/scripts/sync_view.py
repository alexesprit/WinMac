"""Native evidence windows on even offsets. Keywords name positive control families.
A single event can produce several of these windows, or none. No length inference.
"""
from pathlib import Path
from collections import Counter
import csv,sys,hashlib
root=Path(__file__).resolve().parents[2]
names={'2751':'tg','0751':'rendezvous','0f69':'wg_device','8767':'wg_texture_a','875f':'wg_texture_b',
       '0f2b':'scope2','0f2f':'scope3','8726':'texture_a','871e':'texture_b','8727':'local_a','871f':'local_b'}
prefix={bytes.fromhex(k+'0006'):v for k,v in names.items()}
def windows(b):
    for i in range(0,len(b)-5,2):
        op=prefix.get(b[i:i+4])
        if op:
            suffix=b[i+4:i+6].hex()
            yield i,op,suffix
def row(folder,name):
    path=folder/name
    main=Path(str(path)+'.metallib.archive.bin').read_bytes()
    ll=next(p for ext in ('.ll','-typed.original.ll') if (p:=Path(str(path)+ext)).is_file()).read_text()
    counts=Counter((op,s) for _,op,s in windows(main))
    allop=Counter(op for _,op,s in windows(main))
    other=' '.join(f'{o}.{s}={n}' for (o,s),n in sorted(counts.items()) if s!='0000')
    return [name,len(main),ll.count('call void @air.wg.barrier('),ll.count('call void @air.atomic.fence('),
        ll.count('call void @air.fence_texture'),counts['tg','0000'],*[allop[k] for k in names.values()],other,hashlib.sha256(main).hexdigest()]
def wave():
    d=root/'msc/artifacts/waves'
    for k in ['self','pair','odd','chain','force','diamond','exec','scc']:
        for v in ['v0','v2','v3','v0_loopref','v0_nounroll','v2_loopref','v2_nounroll']:
            yield d,f'large_{k}_{v}'
def app():
    d=root/'replay/artifacts'
    for name in ['A-hair','hair-v2','hair_writer','current','stock-exact','stock-exact-first','stock-exact-last',
                 'stock-exact-local','view-bounded-relaxed','view-bounded-relaxed-local',*sys.argv[1:]]:
        yield d,name
if __name__=='__main__':
    w=csv.writer(sys.stdout)
    w.writerow(['name','bytes','wgAIR','atomicAIR','texAIR','exactTG',*names.values(),'additional_suffixes','sha'])
    for runs in [wave,app]:
        for p,n in runs():w.writerow(row(p,n))
