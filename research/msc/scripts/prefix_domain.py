"""Test the three previously unvisited case arms on untouched sibling interpreters."""
from prefix_middle import *
import prefix_admit as ac
import prefix_phi as monitor
domain=dest/'domain';domain.mkdir(exist_ok=True)
def programs():
    a=[h for h in hashes() if targets(h)]
    assert len(a)==15 and all(len(targets(h))==3 for h in a)
    return a
@lru_cache(None)
def cells():
    old=table(mid/'ad87-positive-view.csv')
    slots=sorted({int(q['pos']) for q in old if not int(q['word'])})
    assert len(slots)==4 and not any(x%8 for x in slots)
    return slots
def prepare(h,case):
    cfg,*rest=tr.scenario(h,'lit-uneven')
    branch,record=case.split('-')
    assert branch in ('special','index','match','scale')
    pos=int(record)
    assert 0<=pos<24
    off=128*pos
    cfg.append(fixtures.buf(65,1788,1.))
    cfg.extend((1,89,i,1<<(pos+8),1) for i in cells())
    if branch in ('special','match'):
        cfg.append((0,73,off+4,0x78000000|(511<<9),1))
        if branch=='special':cfg.append((0,18,13,8190,1))
    else:
        cfg.extend([(0,73,off+26,1<<16,1),(0,16,0,1<<7,1),(0,73,off+24,255<<24,1)])
        if branch=='scale':cfg.append((0,73,off+4,0,1))
        else:cfg.append(fixtures.buf(73,512*pos+204,0.))
    return cfg,*rest
def directory(h,case,n,version):return domain/f'{h[:4]}-{case}-{n}-{version}'
def execute(mode,h,case,n=1,version='stock'):
    assert h in programs()
    env=dict(vars(tr),scenario=prepare,location=directory)
    return FunctionType(tr.source.__code__,env)(mode,h,case,n,version,View)
def active(h,case):
    k,r=case.split('-')
    index={'special':0,'index':1,'match':2,'scale':1}[k]
    return targets(h)[index],fixtures.targets['uneven'][0][int(r)%8]
def screen(mode,case):
    records=[];count=Counter()
    for h in programs():
        d,rc=execute(mode,h,case)
        if rc:
            text=(d/'cpu.log').read_text()
            err=next((s for s in text.splitlines() if s.startswith('group0 ')),text.splitlines()[-1][:120])
            records.append([h,case,rc,0,'','',err]);print(h[:4],rc,err,flush=True);continue
        profiles=visits(d)
        k,num=active(h,case)
        hits=[profiles[i] for i in targets(h)]
        expect=[16*(num-1) if i==k else 0 for i in targets(h)]
        mask=mask_hist(d)
        passed=int(hits==expect)
        count[tuple(hits)]+=1
        records.append([h,case,rc,passed,hits,mask,sha(d/'ref-292.bin')])
        if not passed:print(h[:4],hits,'expected',expect,flush=True)
    print(case,sum(q[3] for q in records),count,flush=True)
    summary(mode,'domain/probe-'+case,'program case status active hits masks result',records)
if __name__=='__main__':
    for tag in sys.argv[2:]:screen(sys.argv[1],tag)
