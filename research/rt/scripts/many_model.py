"""Compose the seven previously checked, full-grid consumers by unique XY owner.
Construct the oracle before dispatch. Preserve high-half payload for ordering.
"""
from class_link import *
from pathlib import Path
import struct
ma=cg/'many';mr=cr/'many'
for p in (ma,mr):p.mkdir(exist_ok=True)
ordinals=[0,1,2,16,17,18,19]
patterns=['rows','mixed','heavy','band','single','four']
def settings():
    items=[]
    for ordinal in ordinals:
        h=allclasses[ordinal]
        assert h in family
        sampler,extra,*_=model.layout(h)
        _,env,images=sources(h,extra)
        assert int(env['STUDY_COMPARE'])==sampler
        items.append([ordinal,h,sampler,extra,model.fm/(h+'.slots')])
    return items
def many_code():
    s=c.cpp().replace('ClassInputs','ManyInputs')
    s=model.replace(s,'#include "class_inputs.hpp"','#include "class_inputs.hpp"\n#include "class_many.hpp"')
    return model.replace(s,'ManyInputs in(atoi(argv[3]),atoi(argv[4]),atoi(argv[5]),atoi(argv[6]),atoi(argv[7]));',
                        'ManyInputs in(atoi(argv[5]));')
def cpu():
    body=ma/'checked.cpp';body.write_text(many_code())
    sp.run(['xcrun','clang++','-O2','-std=c++17','-ffp-contract=off','-I',code,'-I',c.ca,body,'-o',ma/'checked'],check=True)
def membership(case):
    out=list(c.lists(ma/case/'model',1024,280))
    assert {i for i,q in out if q}<=set(ordinals)
    groups={i:sorted(q) for i,q in out if i in ordinals}
    flat=[v&65535 for q in groups.values() for v in q]
    assert sorted(flat)==[x+256*y for y in range(32) for x in range(32)]
    assert not any(c.words(ma/case/'model',278))
    return groups
def checked(case,mode):
    d=ma/case;log=mr/case
    for p in (d,log):p.mkdir(exist_ok=True)
    if mode=='run' and not (d/'model-279.bin').is_file():
        with (log/'host.log').open('w') as f:
            sp.run([ma/'checked',c.ca/(classify+'.ops'),d/'model','32','32',str(patterns.index(case)),'31','0'],
                   check=True,stderr=f,stdout=f)
    assert 'issues=0 ' in (log/'host.log').read_text()
    return membership(case)
def reference(case,mode):
    selected=checked(case,mode)
    result={};pieces=[];events={};counts=[]
    for ordinal,h,_,extra,_ in settings():
        keys=[q&65535 for q in selected[ordinal]];counts.append(len(keys))
        if not keys:continue
        chosen,_,sources0=sources(h,extra)
        slots={(word&255,word>>8) for word in keys}
        subset={xy:vals for xy,vals in chosen.items() if ((xy[0]*3+2)//8,(xy[1]*3+2)//4) in slots}
        assert not set(events).intersection(subset) and subset
        events.update(subset)
        pieces.append([ordinal,h,len(keys),len(subset)])
        for slot in range(281,291):
            f=sources0[slot];b=f.read_bytes()
            sentinel=struct.pack('<4f',*(.25+(i+slot%7)/32 for i in range(4)))
            if slot not in result:result[slot]=bytearray(sentinel*(len(b)//16))
            value=result[slot]
            assert len(value)==len(b)
            if slot in [283,284]:
                for x,y in subset:
                    off=16*(x+86*y)
                    for z in range(68):
                        value[off:off+16]=b[off:off+16];off+=16*86*43
            else:
                for x,y in slots:
                    off=16*(8*x+256*4*y)
                    for k in range(4):value[off:off+128]=b[off:off+128];off+=4096
    assert len(events)==3570 and sum(counts)==1024
    resultrows=[]
    for slot,blob in result.items():
        path=ma/case/f'expected-{slot}.bin'
        if mode=='run':path.write_bytes(blob)
        assert path.read_bytes()==blob
        resultrows.append([slot,len(blob),sha(path)])
    store_table(mr/case/'coverage.csv','class hash entries owners',pieces,mode)
    store_table(mr/case/'expected.csv','slot bytes sha',resultrows,mode)
    print(case,counts,len(events),sum(len(v) for v in events.values()),flush=True)
    return events,result
def batch_model(mode):
    assert (ma/'checked.cpp').read_text()==many_code()
    lines=[]
    for case in patterns:
        events,_=reference(case,mode)
        groups=membership(case)
        lines.append([case,*[len(q) for q in groups.values()],len(events),sum(len(q) for q in events.values()),
                      *c.record(ma/case/'model',1024)])
    store_table(mr/'coverage.csv','pattern n0 n1 n2 n16 n17 n18 n19 columns ranges counts0 keys0 counts1 keys1',lines,mode)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':cpu()
        else:batch_model(arg)
