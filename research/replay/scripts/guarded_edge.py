"""Differential checks. CPU expectations deliberately left as placeholders."""
import random, struct
from guarded import *
def make():
    result=[]
    for suffix in [str(k) for k in range(8)]+['mixed','finite','tiny','nan','long','inf','signed']:
        case='edge-'+suffix
        m,inner,n=64,(520 if suffix=='long' else 8),128
        data=plistlib.loads(fixtures(f'layout-{m}-{inner}-{n}').read_bytes())
        rng=random.Random(20261215)
        def word(key,i):
            if suffix.isdigit(): return i+8192*int(suffix) if key=='initial' else 0
            if suffix in ('long','mixed'):return rng.randrange(65536)
            if suffix=='finite':return rng.randrange(0x7c00)|(rng.randrange(2)<<15)
            if suffix=='tiny':return rng.randrange(0x401)|(rng.randrange(2)<<15)
            if suffix=='nan':return 0x7c00|rng.randrange(1,1024)|(rng.randrange(2)<<15)
            if suffix=='inf':return rng.choice([0x7c00,0xfc00,0x8000,0,0xbc00,0x3c00])
            if suffix=='signed':return (i%2)<<15
            raise ValueError(suffix)
        for key,start in [('left',72),('right',104),('initial',56)]:
            arr=bytearray(data[key])
            for i in range(len(arr)//2-start-8): struct.pack_into('<H',arr,(start+i)*2,word(key,i))
            data[key]=bytes(arr)
        data['expected']=data['initial']
        path=t/(case+'.wmf2')
        blob=plistlib.dumps(data,fmt=plistlib.FMT_BINARY)
        if path.exists():assert path.read_bytes()==blob
        else:path.write_bytes(blob)
        result.append(case)
    return result

def classify(label='edge'):
    check(label)
    out=r/label
    with (out/'deltas.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('case mode changed both_nan other'.split())
        for case in json.loads((out/'manifest.json').read_text())['cases']:
            def words(name):
                return memoryview((out/case/(name+'.bin')).read_bytes()).cast('H')[56:-8]
            def nan(x): return x&32767>0x7c00
            for k in panel:
                delta=[(x,y) for x,y in zip(words('dxil'),words(k)) if x!=y]
                both=sum(nan(x) and nan(y) for x,y in delta)
                w.writerow([case,k,len(delta),both,len(delta)-both])
                if delta:print(case,k,len(delta),both,delta[:1])

if __name__=='__main__':
    if sys.argv[1]=='run':run('edge',make(),4)
    classify()
