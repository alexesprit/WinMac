"""Does the number of predecessors of the early join explain four copies?
Interventions here deliberately change behavior. Compile-only for all variants.
"""
from exp_cfg import *
cases=['xxx','1xx','01x','001','000','0xx','00x','x0x','xx0','xx1','x1x']
def intervention(s,k):
    g=Graph(s)
    trace=['6517','6559','6585']
    text=s.splitlines(keepends=True)
    pred=set()
    reach=True
    for b,state in zip(trace,k):
        assert g.br[b][0]=='6660'
        if state in '01':
            i=g.blocks[b][-1]
            text[i],num=re.subn(r'br i1 %\d+,',('br i1 true,' if state=='1' else 'br i1 false,'),text[i])
            assert num==1
        if reach and state!='0':pred.add(b)
        if state=='1':reach=False
    if reach:pred.add('6636')
    return ''.join(text),pred
def execute(stage):
    q=key('1c4b');h=q['hash']
    lib,s,body=reference(q)
    folder=files/h
    assert original(q)=='offline'
    rows=[]
    for k in cases:
        text,pred=intervention(s,k)
        def call(name,src):return build(folder,q,lib,src,name,'offline',stage)
        ops=[v for v in matcher.finditer(text) if v[2]!='rsqrt']
        assert len(ops)==7 and ops[6][1]=='6941'
        before=call('baseline' if k=='xxx' else 'p'+k,text)
        variant=edits(text,ops,lambda i:i==7)
        after=call('single7' if k=='xxx' else 'p'+k+'alt',variant)
        status,pc=classify(before,after)
        assert all(x=='log2' for x in pc.values())
        if k=='xxx':assert before==body
        n=sum(op=='log2' for _,op in new.scan(before))
        row=[k,len(pred),len(before),len(after)-len(before),status,len(pc),n,' '.join(map(str,pc)),digest(before),digest(after)]
        rows.append(row);print(*row[:7],flush=True)
        if stage=='run':
            with (rawdir/'fanin.csv').open('w') as f:
                w=csv.writer(f);w.writerow('condition pred bytes delta status copies total_log offsets before after'.split());w.writerows(rows)
    if stage=='audit':assert [list(v.values()) for v in read(rawdir/'fanin.csv')]==[list(map(str,row)) for row in rows]
if __name__=='__main__':execute(sys.argv[1])

