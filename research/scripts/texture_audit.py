"""Recheck serialized texture experiments without Metal. No external modules."""
from pathlib import Path
import csv,re,struct,statistics,hashlib,collections
R=Path(__file__).resolve().parents[1]
m=R/'msc';a=m/'artifacts';raw=m/'raw';d=a/'waves'
def rows(p):return list(csv.DictReader(p.read_text().splitlines()))
def sha(p):return hashlib.sha256(p.read_bytes()).digest()
def image(air):
    # For each constant-false inner back edge, follow the CFG to
    # the true branch. The false branch must bypass the texture sample.
    text=air.read_text()
    labels=list(re.finditer(r'^(\d+):',text,re.M))
    blocks={p[1]:text[p.end():q.start() if q else None] for p,q in zip(labels,labels[1:]+[None])}
    count=0
    for join,body in blocks.items():
        m=re.search(r'br i1 false, label %(\d+), label %(\d+)',body)
        if not m:continue
        header=blocks[m[1]]
        b=re.search(r'br i1 %[^,]+, label %(\d+), label %(\d+)',header)
        assert b and b[2]==join,(air,join,header[-120:])
        active=blocks[b[1]]
        assert active.count('@air.sample_texture_2d')==1 and re.search(r'br label %'+join+r'\b',active)
        assert '@air.sample_texture' not in header+body
        count+=1
    return count
def captures():
    scans=rows(raw/'inner-scan.csv')
    assert len(scans)==429 and sum(int(r['changed']) for r in scans)==14
    for row in scans:
        h=row['hash']
        same=sha(a/'first-strict'/(h+'.dxil'))==sha(a/'inner/panel'/(h+'-inner.dxil'))
        assert same==(int(row['accepted'])==0)
    assert sum(int(r['accepted']) for r in scans)==110
    order=rows(raw/'inner-order.csv')
    assert sum(int(r['accepted']) for r in order)==114
    assert sum(int(r['escaped']) for r in order)==12
    trace=rows(raw/'inner-escapes.csv')
    assert len(trace)==78 and all(r['consumers'] for r in trace)
    controls=(raw/'inner-controls.log').read_text()
    assert len(re.findall('^control .* true$',controls,re.M))==2
    assert len(re.findall('^control .* false$',controls,re.M))==8
    assert '36 passed; 0 failed' in controls
    final=rows(raw/'inner-final.csv')
    before={r['hash']:r for r in rows(raw/'inner-panel.csv') if r['variant']=='base'}
    assert len(final)==len(before)==14
    for r in final:
        h=r['hash'];n=int(r['selected'])
        f=a/'inner/guard'/(h+'-branch')
        assert image(Path(str(f)+'-typed.original.ll'))==n
        assert Path(str(f)+'.metallib.archive.bin').stat().st_size==int(r['main_B'])
        for field,delta in zip(('dx_first','dx_nonuniform_image','dx_nonuniform_sampler','air_first','air_false','air_samples2d'),(-n,n,0,-n,n,0)):
            assert int(r[field])-int(before[h][field])==delta
    assert sum(int(r['selected']) for r in final)==114
def bits(v):return struct.unpack('I',struct.pack('f',v))[0]
def audit():
    captures()
    for c in ['keys','partial','reverse']:
        assert sha(d/f'tex_{c}_branch.metallib.archive.bin')==sha(d/f'tex_{c}_guard.metallib.archive.bin')
        assert len({sha(d/f'tex_{c}_{v}.gfx') for v in ['base','inner','branch','inner40','base40']})==1
    statics={'same':(1,1),'i2':(2,1),'i8':(8,1),'i32':(32,1),'s2i4':(4,2),'s4i8':(8,4)}
    for c in statics:
        assert len({sha(d/f'tex_{c}_{v}.gfx') for v in ['base','inner','inner40','base40']})==1
    paired=[];known=set();total=0
    labels=['inner-single','inner-1','inner-2','inner-dynamic40','inner-dynamic1','inner-dynamic2','inner-air1','inner-air2','inner-guard1','inner-guard2']
    for label in labels:
        p=raw/label
        summary=rows(p/'summary.csv')
        grouped=collections.defaultdict(dict)
        for r in summary:grouped[r['case']][r['variant']]=r
        assert len(grouped)==(6 if label in labels[:3] else 18)
        for case,variants in grouped.items():
            n=32 if label=='inner-single' else 65536
            expected=(p/(case+'.expected')).read_bytes()
            assert len(expected)==4*n
            static=case in statics
            prefix=case.split('_')[0]
            if not static:
                inp=(p/(case+'.inputs')).read_bytes()
                assert len(inp)==len(expected)
                keys=memoryview(inp).cast('I')
            key=(case,n,None if static else hashlib.sha256(inp).digest(),hashlib.sha256(expected).digest())
            if key not in known:
                for i,v in enumerate(memoryview(expected).cast('I')):
                    lane=i%32
                    if static:
                        count,samplers=statics[case]
                        tex,s,active=lane%count,(lane//count)%samplers,True
                    else:
                        k=keys[i]
                        tex,s,active=k&31,(k>>5)&3,bool(k&128)
                    u=(7*bool(lane),0,7*(lane&1),0)[s]
                    y=7*bool(lane and s!=3)
                    assert v==bits((1+tex*256+16*y+u) if active else 0),(case,i,v)
                known.add(key)
            samples=rows(p/(case+'.csv'))
            count=3 if label=='inner-single' else 16
            assert len(samples)==count*len(variants)
            assert all(r['errors']==r['guards']=='0' for r in samples)
            total+=len(samples)
            times={}
            for variant,r in variants.items():
                name='tex_'+prefix+'_'+variant
                assert (p/(case+'.'+name+'.out')).read_bytes()==expected+b'\xcc'*256
                assert (d/(name+'.metallib.archive.bin')).stat().st_size==int(r['main_B'])
                speed={int(x['trial']):float(x['us']) for x in samples if x['name']==name and int(x['trial'])>=2}
                assert len(speed)==count-2 and abs(statistics.median(speed.values())-float(r['median_us']))<=0.0001
                times[variant]=speed
            if 'base' not in times:continue
            for v,speed in times.items():
                if v=='base':continue
                ratios=[speed[t]/base for t,base in times['base'].items()]
                paired.append([label,case,v,len(ratios),statistics.median(ratios),min(ratios),max(ratios)])
    with (raw/'inner-paired.csv').open('w') as f:
        w=csv.writer(f);w.writerow('run case variant trials median_ratio min_ratio max_ratio'.split());w.writerows(paired)
    for label,variants in [('wf-1',4),('wf-2',3)]:
        p=raw/label;trials=rows(p/'samples.csv')
        assert len(trials)==11*16*variants
        for x in trials:assert x['guards']=='0' and (x['name']=='wf_branch' or x['errors']=='0')
        for r in rows(p/'summary.csv'):
            name=r['case'];file=p/(name+'.wf_'+r['name']+'.out')
            got=file.read_bytes()
            assert got[-256:]==b'\xcc'*256
            expected=(p/(name+'.expected')).read_bytes()
            if r['name']!='branch':assert got[:-256]==expected
            elif name=='i32':assert int(r['max_errors'])==63488
    print(f'Nested texture controls, {total} translated dispatches, 114 guarded samples and fallback checks passed')
if __name__=='__main__':audit()
