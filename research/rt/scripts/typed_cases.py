"""Make mask-dependent typed Resolve results with known guard addresses."""
from typed_cpu import *
cases={
  'off':[], 'one':[0], 'top':[23], 'pair':[0,23], 'eight':list(range(8)),
  'dense':list(range(24)), 'across':[0,24,63,120,247],
  'stripe':[0,1,2,3,23,24,32,63],
  'half':list(range(0,248,8)),
}
def recipe7(indices,stripes=False,m=1,intensity=1):
    assert all(0<=i<248 for i in indices)
    a=recipe(m)+[(0,93,3*i,1<<27,1) for i in range(128)]
    a.extend([buf(280,40,0),buf(280,36,1),buf(280,20,0),buf(280,24,-1)])
    a.extend([(5,278,0,3 if stripes else 0,16384),buf(199,1840,.5,8)])
    a.extend([buf(77,j*4,x) for j,x in enumerate([.5,.25,.125,4])])
    words=[0]*8
    for i in indices:
        o,bit=divmod(i+8,32)
        words[o]|=1<<bit
        if o:words[0]|=1<<(o-1)
    a.extend([(1,89,j,v,1) for j,v in enumerate(words)])
    for i in indices:
        a.extend([(0,73,i*128+4,0x3c00<<17,1),(0,73,i*128+11,0x3c00,1)])
        a.extend([buf(73,i*512+o,v) for o,v in [(0,1),(56,1),(88,intensity)]])
    return a
def make7(key):return recipe7(cases[key],key=='stripe')
def label(key,n):return f'checked-{key}-{n}'
def verify7(name,n,indices,strict=True):
    d=save/name
    info=json.loads((d/'cpu.json').read_text())
    assert info['status']==0 and info['args'][3:5]==['7',str(n)]
    assert info['hashes']==[sha(Path(x)) for x in info['args'][:3]]
    text=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text
    assert 'nonfinite_comparisons=0 partial_masks=0' in text
    h=[line.split() for line in text.splitlines() if line.startswith('handle ')]
    assert len(h)==131 and all(x==y and int(x)<320 for _,_,_,x,y in h)
    dims=dict(tuple(map(int,line.split())) for line in (space/(focus+'.slots')).read_text().splitlines())
    dims.update({0:2,300:11,301:11,302:10,303:11,290:4106})
    ann={r['name']:r for r in csv.DictReader((raw/'dynamic.csv').open())}
    for _,k,_,x,y in h:
        z=ann[k]
        assert not z['slot'] or x==z['slot'],(k,x,z)
        a,b=dims[int(x)],int(z['kind'])
        assert a==b or a==11 and b==12 or int(x)==302 and b==11,(k,x,a,b)
    stats={int(x['block']):int(x['hits']) for x in csv.DictReader((d/'cpu.csv').open())}
    assert stats[1122]==32*n*8*int(bool(indices)) and stats[1124]==32*n*len(indices)
    if strict:assert stats[1154]==stats[1124]
    mask=0
    for i in indices:mask|=1<<((i+8)%32)
    ors=re.findall(r'reduction v(\d+) calls (\d+) OR (\w+)',text)
    assert ors==([(str(k),str(8*n),f'{mask:08x}') for k in [78399,78401]] if indices else [])
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    addrs={((i%128)<<7)+(i//128) for i in range(32*n)}
    fields=[name,n,len(indices),stats[1124],stats[1154],sum(x>0 for x in stats.values())]
    for slot in outputs:
        data=(d/f'ref-{slot}.bin').read_bytes()
        vals=struct.unpack('<32768I',data)
        assert {i for i,x in enumerate(vals) if x!=0xa3a3a3a3}==addrs
        hist=Counter(vals[i] for i in addrs)
        fields.extend([len(hist),f'{vals[0]:08x}',sha(d/f'ref-{slot}.bin')])
    return fields
def audit7(key,n):
    d=save/label(key,n)
    assert [tuple(map(int,line.split())) for line in (d/'input.cfg').read_text().splitlines()]==make7(key)
    return verify7(d.name,n,cases[key])
def sweep7(way,n,keys):
    rows=[]
    for key in keys:
        name=label(key,n)
        if way=='cpu':
            z=simulate(name,7,n,99999 if n==1 else 0,make7(key),False)
            if z.returncode or 'nonfinite_comparisons=0 partial_masks=0' not in z.stderr:
                print(name,z.returncode,[l for l in z.stderr.splitlines() if l.startswith(('group','nonfinite_'))][:3],flush=True);continue
        row=audit7(key,n);rows.append(row)
        print(*row[:8],*row[9:11],flush=True)
    path=save/('grid-'+str(n)+('' if list(keys)==list(cases) else '-subset')+'.csv')
    with path.open('w') as f:
        w=csv.writer(f);w.writerow('name n bits visits active blocks unique290 first290 digest290 unique292 first292 digest292'.split());w.writerows(rows)
if __name__=='__main__':sweep7(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or cases)
