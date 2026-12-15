"""Localize one result group to one archived compute-table literal."""
from lane_predict import *
def pool(b):
    t=meta.table(b,meta.table(b)[0])
    p=t[13]+get(b,t[13]);n=get(b,p)
    assert p+4+n<=len(b)
    return p+4,b[p+4:p+4+n]
def starts(e):
    tok,st,bi=e.name.split('-');s=int(st);bias=int(bi)
    widths=expected(int(tok[-1]),s,bias)
    return list(itertools.accumulate([bias]+widths))[:-1],widths
def catalog(task):
    rows=[]
    for e in [*new_shapes(),*unseen()]:
        st,w=starts(e);b=sections(e)['__GPU_METADATA'];p,literals=pool(b)
        assert len(literals)%2==0
        stored=[v for v, in struct.iter_unpack('<H',literals) if v]
        found=sorted(stored)==sorted(j for j in st if j>=256)
        six=[entry(b,r) for r in records(b) if entry(b,r)[0]==6]
        rows.append([e.name,json.dumps(w),json.dumps(st),p,literals.hex(),json.dumps(stored),json.dumps(six),int(found)])
    save(logs/'grid-literals.csv','name widths starts offset bytes u16 records exact',rows,task)
    print('literal files',Counter(q[-1] for q in rows))
def shifted(e,k,delta):
    values,widths=starts(e);words=widths[k];start=values[k]
    _,step,base=e.name.split('-');step=int(step);base=int(base)
    assert 0<=start+delta and start+words+63*step+delta<=16384 and abs(delta)>4
    text=e.text
    for n in range(start,start+words):
        before=f'+{n}];';assert text.count(before)==1
        text=text.replace(before,f'+{n+delta}];')
    def cpu(i,b):
        unshifted=(step*i+base)*4
        data=bytearray(b[unshifted:unshifted+16])
        r=(start-base)*4
        begin=unshifted+r+delta*4
        data[r:r+words*4]=b[begin:begin+4*words]
        yield 16*i,bytes(data)
    return Example(f'lit-{e.name}-{k}-{delta}',text,cpu)
def controls():
    for st in (1,2,4,8,32):
        for bias in (396,397,398,399):
            e=gather(4,st,bias)
            for k in range(len(starts(e)[0])):
                for delta in (64,1024):yield e,k,delta,shifted(e,k,delta)
def matches(e,k,delta,y):
    x=sections(e);b=x['__GPU_METADATA']
    start=starts(e)[0][k];off,lit=pool(b)
    at,=[off+j for j in range(0,len(lit),2) if struct.unpack_from('<H',lit,j)[0]==start]
    projected=b[:at]+struct.pack('<H',start+delta)+b[at+2:]
    z=sections(y)
    changes=sorted(a for a in x if z[a]!=x[a])
    return b,projected,at,changes,set(changes)<=set(['__GPU_STATS_MD','__GPU_METADATA','obj']) and z['__GPU_METADATA']==projected
def inspect(task):
    rows=[]
    for e,k,delta,y in controls():
        b,q,p,d,ok=matches(e,k,delta,y)
        word,width=starts(e)
        rows.append([e.name,k,word[k],width[k],delta,y.name,p,p-pool(b)[0],int(ok),json.dumps(d)])
    save(logs/'grid-pool-matches.csv','name group pos width delta other literal offset match differences',rows,task)
    print('metadata-only',Counter((r[3],r[-2]) for r in rows))
def check_outputs(src,y,beg,width):
    for j in [0,1]:
        a=src.path(f'{j}.out').read_bytes();b=y.path(f'{j}.out').read_bytes()
        changed=[p for p in range(0,len(a),4) if a[p:p+4]!=b[p:p+4]]
        assert changed==[16*i+4*c for i in range(64) for c in range(beg,beg+width)]
def test(task):
    rows=[]
    for e,k,delta,y in controls():
        b,q,p,d,ok=matches(e,k,delta,y)
        starts0,widths=starts(e)
        check_outputs(e,y,starts0[k]-starts0[0],widths[k])
        if not ok:continue
        rows.append(exchange(task,'pool',e,y,'__GPU_METADATA',b,q,['__GPU_METADATA']))
    save(logs/'grid-pool-swaps.csv',spec,rows,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':generate(task,'grid-pool',[y for *_,y in controls()])
        else:{'catalog':catalog,'inspect':inspect,'test':test}[step](task)
