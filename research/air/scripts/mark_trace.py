"""Match altered rows with the synthetic table, then fold each independent per-lane stream."""
from mark_cpu import *
def test_failure(task):
    old_env=dict(invoke.__globals__,
                 keys=lambda which:keys(which,True),
                 cpu_path=lambda w,t,l:logmark/f'cpu-{w}-{t}-{l}')
    failed=FunctionType(invoke.__code__,old_env,argdefs=invoke.__defaults__)
    for tag in ('control','p0','q0','p4','q4'):
        old=failed(task,'probe',tag,'lit.tag.4')
        failed(task,'intact',tag,'lit.tag.4')
        bad=keys('probe',True)
        old_config=json.loads((old/'settings.json').read_text())
        assert old_config['values']==''.join(f'{key}={delta},' for k,ids in bad.items() for key,delta in zip(ids,changes(tag)[k]) if delta)
        assert not set(sum(bad.values(),[]))&set(sum(keys('probe').values(),[]))
        assert sha(old/'ref-290.bin')==sha(logmark/'cpu-probe-control-lit.tag.4/ref-290.bin')
def mapped(task,tag,label,pattern=patterns):
    p=[invoke(task,w,tag,label,pattern) for w in ('intact','probe')]
    a,b=p
    assert pt.visits(a)==pt.visits(b)
    for f in ['input.cfg','ref-292.bin','ref-294.bin']:assert sha(a/f)==sha(b/f)
    reads=wc.nad.lines(a,'raw65')
    assert reads==wc.nad.lines(b,'raw65') and len(reads)==pd.access((a/'cpu.log').read_text())[65][0]
    assert keys('intact')==keys('probe')
    ids={v:(k,i) for k,vs in keys('intact').items() for i,v in enumerate(vs)}
    words=[0]*16384
    for line in (a/'input.cfg').read_text().splitlines():
        kind,slot,word,value,num=map(int,line.split())
        if kind==0 and slot==65:
            assert 0<=word<word+num<=len(words)
            words[word:word+num]=[value]*num
    visits=[pt.visits(a)[k] for k in blocks()]
    seen=Counter();seq=[];counts=Counter()
    result=[0xa3a3a3a3]*32768;shift=changes(tag,pattern)
    for lid in range(32):
        row=[(ids[k],off,width,x) for grp,l,k,off,width,x in reads if l==lid and k in ids]
        assert len(row)%5==0
        digest=wc.seed
        for pos in range(0,len(row),5):
            (block,_),_,_,_=row[pos]
            counts[lid,block]+=1;idx=counts[lid,block]
            seen[block]+=1
            group=row[pos:pos+5]
            values=[];offsets=[]
            for j,((blk,index),off,width,value) in enumerate(group):
                assert (blk,index,width)==(block,j,1)
                word=bases[j]+4*idx+shift[block][j]
                assert 0<=word<16384 and word*4==off and words[word]==value,(word,value,words[word])
                values.append(value);offsets.append(word)
            for v in [block,*values]:digest=((digest*16777619)^v)&0xffffffff
            seq.append([lid,pos//5,block,idx,*offsets,*values,digest])
        result[128*lid]=digest
    assert visits==[seen[k] for k in blocks()]
    assert struct.pack('<32768I',*result)==(b/'ref-290.bin').read_bytes()
    if tag!='control':assert sum(v for k,v in seen.items() if any(shift[k]))>0
    save(b/'sequence.csv','lane step block index pos0 pos1 pos2 pos3 pos4 x y z w scale digest',seq,task)
    return [label,tag,len(seq),json.dumps(visits),sha(b/'sequence.csv'),sha(a/'ref-290.bin'),sha(b/'ref-290.bin'),sha(a/'ref-292.bin'),sha(a/'input.cfg')]
def verify(task,stage,cases,tags,pattern=patterns):
    data=[]
    for label in cases:
        cases0=[mapped(task,t,label,pattern) for t in tags]
        print(label,len(cases0),sum(q[2] for q in cases0),len(set(q[6] for q in cases0)),'digests',flush=True)
        data+=cases0
    save(logmark/f'{stage}-events.csv','label tag rows visits trace final digest aux cfg',data,task)
if __name__=='__main__':
    test_failure(sys.argv[1])
    verify(sys.argv[1],'marks',['lit.tag.4','lit.fade.6'],['control']+markers)
