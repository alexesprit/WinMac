"""Check source order, compiler stats proxy, GPU references and stored hardware evidence."""
from meta import *
from spills import *
def order(s):
    code=s[s.index('entry:'):s.index('ret void')]
    result=[]
    addr={'%i':0}
    for line in code.splitlines():
        a1=re.search(r'(%\w+) = add i32 %i, (\d+)',line)
        a2=re.search(r'(%\w+) = zext i32 (%\w+) to i64',line)
        a3=re.search(r'(%\w+) = getelementptr inbounds i32, i32 addrspace\(1\)\* %x, i64 (%\w+)',line)
        read=re.search(r'load (?:volatile )?i32, i32 addrspace\(1\)\* (%\w+),',line)
        if a1:addr[a1[1]]=int(a1[2])
        if a2 and a2[2] in addr:addr[a2[1]]=addr[a2[2]]
        if a3:addr[a3[1]]=addr[a3[2]]
        if read:result.append(addr[read[1]])
    return result
def check(mode):
    assert sha(n/'idx-predictions.csv')=='57fce75b4e2fc7f720a375a19bbc36f55acc0022719b4dea973039eb4ac14825'
    assert sha(n/'predicted.csv')=='3eb1a64044c7ba5f0e0f538b1fab35052f383452e6c64cce85e7094d81ef3602'
    assert len(rows(n/'checks.csv'))==409 and not any(int(q['misses']) for q in rows(n/'checks.csv'))
    for size in [124,125,126,127,128,132,144,160,192,320,'p']:
        x=body(size) if size!='p' else (m/'private-uint-128.bin').read_bytes()
        assert not any(z in [0x35,0xb5] for z in x[::2])
    assert all(int(t['changed_words'])==64 for t in rows(n/'idx-swaps.csv'))
    for panel in ['pilot','round']:
        for q in rows(n/('spill-'+panel+'.csv')):
            assert int(q['changed'])==(0 if q['action']=='wr' else 64)
            assert int(q['wrong'])==(64 if q['action']=='dup' else 0)
    for panel in ['pilot','more']:
        for q in rows(n/('keep-'+panel+'.csv')):
            assert int(q['changed'])==(0 if q['action']=='retain' else 64)
            assert int(q['wrong'])==0 and int(q['zero_mismatch'])==64
    inputs=rows(n/'ordered/schedule-ir.csv')
    assert len(inputs)==112
    refs={(v['size'],v['layout']):v for v in inputs if v['panel']=='normal'}
    records=[]
    for v in inputs:
        size=int(v['size']);s=(m/(v['key']+'.ll')).read_text()
        seq=order(s)
        expected=list(range(0,size*64,64))
        if not v['layout'].endswith('asc') and v['layout']!='half':expected.reverse()
        assert seq==expected,(v['key'],seq[:6],expected[:6])
        if v['panel']=='pure':
            orig=refs[v['size'],v['layout'][5:]]
            assert (orig['main']==v['main'])==(v['layout']!='pure-asc')
        records.append([v['key'],v['panel'],v['layout'],len(seq),seq[0],seq[-1],v['before_xor']])
    save(n/'ordered/indices.csv','key panel layout loads first last before',records,mode)
    by_panel=[]
    for panel in ['normal','narrow','pure','free']:
        data=rows(n/f'ordered/{panel}-512.csv')
        assert len(data)==56 and all(int(z['samples'])==11 for z in data)
        for z in data:
            if panel in ('pure','free'):assert int(z['f14'])==0
            size=int(z['size'])
            ref=(n/f'ordered/{panel}-{size}-512-{z["reverse"]}.bin').read_bytes()
            start=struct.unpack_from('<512I',ref)
            for i in range(64):
                h=i+12345
                for k in reversed(range(size)):h=((h^(val(k*64+i)&(65535 if panel=='narrow' else 0xffffffff)))*0x01000193)&0xffffffff
                assert h==start[i*8]
            assert ref[-256:]==b'\xcc'*256
        by_panel.append([panel,len(data),len(data)*12,sum(int(z['overlaps']) for z in data)//4])
    save(n/'ordered/orders.csv','panel paths samples overlaps',by_panel,mode)
    print(by_panel)
    counts=[]
    for key in ['controls','originals','retained']:
        data=rows(n/('scan-'+key+'.csv'))
        distinct={}
        for z in data:
            assert z['f14']==z['f41'] and int(z['side2'])*4==int(z['f28'])
            if key!='controls' and int(z['f14'])>0:assert int(z['f0'])==126
            assert int(z['intersect'])==int(z['beyond'])==0
            distinct.setdefault(z['hash'],z)
            assert distinct[z['hash']]['f14']==z['f14']
        for label,D in [('all',data),('unique',list(distinct.values()))]:
            for frame in [False,True]:
                sel=[z for z in D if bool(int(z['f14']))==frame]
                counts.append([key,label,int(frame),len(sel),sum(int(z['writes'])+int(z['reads'])>0 for z in sel),
                               sum(int(z['tight_w'])+int(z['tight_r'])>0 for z in sel)])
    print(counts)
    save(n/'transfer.csv','panel policy frame rows gated tight',counts,mode)
if __name__=='__main__':check(sys.argv[1])
