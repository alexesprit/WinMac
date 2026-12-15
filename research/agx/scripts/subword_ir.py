"""Classify the 106 held programs by their archived AIR and both native detectors."""
from subword_hold import *
from archive_ir import ir
from spill_view import scan,assess
from meta_check import order
def describe(mode,group,c,key):
    arc=m/(key+'.archive')
    ll=arc.with_suffix('.ll')
    if mode=='run' and not ll.exists():ir(arc)
    text=ll.read_text()
    body=text.split('entry:')[1].split('ret void')[0]
    before,after=body.split('call void @air.wg.barrier(')
    width=16 if group=='short' else 32
    assert before.count(f'load volatile i{width},')==body.count('load ')==c
    assert after.count(' xor ')==c and ' xor ' not in before
    u=re.findall(r'(%\w+) = load volatile i\d+,',before)
    pat={'low':r'and i32 (%\w+), 65535','high':r'lshr i32 (%\w+), 16','short':r'zext i16 (%\w+) to i32'}[group]
    early,late=[re.findall(pat,z) for z in [before,after]]
    assert len(u)==c and len(early)+len(late)==c and set(u)==set(early+late)
    assert (early==u if group=='high' else late==u[::-1])
    assert order(text if group!='short' else text.replace('i16','i32'))==[i*64 for i in range(c)]
    x=arc.with_suffix('.bin').read_bytes();meta=fields(arc.with_suffix('.obj'))
    w,r,tw,tr,flag,paired,slots,bad,overlap=assess(x,meta[3])
    narrow=strict(x)
    assert not (overlap or bad)
    fit32=(max(0,c-124)*4+19)//16*16 if c>124 else 0
    fit16=(max(0,c-248)*2+15)//16*16
    return [group,c,key,width,len(early),len(late),fit16,fit32,meta[3],w,r,paired,slots,len(narrow),sha(ll),sha(arc)]
def analyze(mode):
    data=[]
    for group in ('low','short','high'):
        for c,name,*_ in cases_for(group):
            q=describe(mode,group,c,name)
            data.append(q)
            if mode=='run':print(*q[:14],flush=True)
    save(sub/'holding.csv','source count key width early late fit16 fit32 frame writes32 reads32 paired32 total32 hits16 ir archive',data,mode)
    print(Counter((q[0],q[6]==q[8],q[7]==q[8],q[11]>0,q[13]>0) for q in data))
if __name__=='__main__':analyze(sys.argv[1])
