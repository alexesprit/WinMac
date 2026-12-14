"""Stress PR58's existing layout with half patterns. Compare bytes with stock, not CPU NaN policy."""
from pathlib import Path
import sys,tempfile,subprocess as sp,struct,plistlib,random
root=Path(__file__).resolve().parents[1]
a=root/'artifacts'
with tempfile.TemporaryDirectory(dir='/private/tmp') as work:
    f=Path(work)/'edges.wmf2'
    sp.run([a/'tool/target/frame-replay','matmul-layout',f,'256','8','256'],check=True)
    orig=plistlib.loads(f.read_bytes())
for case in ('initial','multiply','add','random','zero'):
    rng=random.Random(42)
    def word(i,kind):
        if kind=='left':
            return {'multiply':i//8 if i%8==0 else 0,'add':(i//8)*257,'initial':0,
                    'random':rng.getrandbits(16),'zero':(i//8%2)<<15}[case]
        if kind=='right':
            return {'multiply':(i%256)*257,'add':0x3c00,'initial':0,'random':rng.getrandbits(16),'zero':0x3c00}[case]
        return {'initial':i,'multiply':0,'add':(i%256)*257,'random':rng.getrandbits(16),'zero':i%2<<15}[case]
    data=orig.copy()
    for kind,start in [('left',72),('right',104),('initial',56)]:
        arr=bytearray(data[kind])
        for i in range(len(arr)//2-start-8):struct.pack_into('<H',arr,2*(start+i),word(i,kind))
        data[kind]=bytes(arr)
    # Placeholder for the runner's CPU slot. Only vs_dxil and guard checks matter.
    data['expected']=data['initial']
    (a/('layout-edge-'+case+'.wmf2')).write_bytes(plistlib.dumps(data,fmt=plistlib.FMT_BINARY))
