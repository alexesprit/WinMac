"""Strict same-ABI array checks and mapping to the embedded native program."""
from upper_air import *
def execute(mode,c,group,v):
    key=name(c,group,v);stem=out/key
    lib=stem.with_suffix('.metallib');arc=stem.with_suffix('.archive')
    obj=stem.with_suffix('.obj');body=stem.with_suffix('.bin')
    expected=[0xcccccccc]*512
    expected[::8]=model_hi(c)
    gold=struct.pack('<512I',*expected)
    assert gold==(n/(base(c).name+'.out')).read_bytes()
    evidence=[]
    for op in ('write','load'):
        log=raw/f'{key}-{op}.log';result=log.with_suffix('.out')
        argv=[out/'load',lib,'test','0',arc,op]
        if mode=='run' and not result.exists():
            with result.open('wb') as fp,log.open('w') as err:
                sp.run(argv,stdout=fp,stderr=err,timeout=60,check=True)
            if op=='write':extract(arc)
        assert 'limits,32,' in log.read_text() and result.read_bytes()==gold
        evidence.extend([sha(log),sha(result)])
    x=body.read_bytes();ds=fields(obj)
    assert arc.read_bytes().count(x)==1
    hits=assess(x,ds[3]);sh=find(x)
    return [key,c,group,v,ds[0],ds[3],len(x),*hits[:2],hits[5],len(sh),sha(body),sha(lib),sha(arc),sha(out/'load'),*evidence]
def panel(mode,c,group):
    inp=rows(raw/f'{group}-{c}-build.csv')
    data=[]
    for i,v in enumerate(variants(group)):
        assert list(inp[i].values())==list(map(str,make('audit',c,group,v)))
        q=execute(mode,c,group,v)
        if mode=='run':print(*q[:11],q[11][:12],flush=True)
        data.append(q)
    save(raw/f'{group}-{c}-device.csv','name count group variant f0 f14 bytes w32 r32 both32 subword native lib archive host write first reload result',data,mode)
    print(group,len(data),len(set(q[11] for q in data)),'mains',flush=True)
if __name__=='__main__':
    build('audit')
    for c in map(int,sys.argv[2:]):
        for g in ('vol','plain','free'):panel(sys.argv[1],c,g)
