"""Attribute the extra suffix to a sign hypothesis. No device submission."""
from exp_one import *
def attempt(q,stage):
    h=q['hash'];folder=files/h
    ref={}
    for t in read(folder/'individual.csv'):
        assert t['outcome']=='ok' and t['sites']=='1'
        ref[t['name']]=int(t['pcs'])
    lib,s,b=reference(q)
    operands=dict(re.findall(r'^  %(\S+) = fneg float %(\S+)\s*$',s,re.M))
    for m in matcher.finditer(s):
        if m[2]!='exp2':continue
        name=m[1];pc=ref[name]
        arg=m[0].split('(float %')[-1][:-1]
        if arg not in operands:
            assert b[pc+2]&0xf0!=0x50
            continue
        assert b[pc+2]&0xf0==0x50
        clean=operands[arg]
        text=s[:m.start()]+m[0].replace('(float %'+arg+')','(float %'+clean+')')+s[m.end():]
        assert text!=s
        y=build(folder,q,lib,text,'sign'+name,'offline',stage)
        edits=changes(b,y)
        yield [h,name,arg,clean,pc,b[pc-6:pc+4].hex(),y[pc-6:pc+4].hex(),
               len(y)-len(b),len(edits),' '.join(f'{off-pc}:{x:02x}>{z:02x}' for off,x,z in edits[:8]),digest(y)]
def execute(stage):
    rows=[]
    for p in ('0452','cbf9','73ac','87bf','9f01'):
        for v in attempt(key(p),stage):
            rows.append(v);print(v[0][:4],*v[1:-1],flush=True)
    path=rawdir/'fneg.csv'
    if stage=='audit':assert [list(q.values()) for q in read(path)]==[list(map(str,row)) for row in rows]
    else:
        with path.open('w') as f:
            w=csv.writer(f);w.writerow('hash name neg operand pc original plain length_delta changed sample altered'.split());w.writerows(rows)
if __name__=='__main__':execute(sys.argv[1])

