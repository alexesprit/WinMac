"""Audit the local measurement bundle without executing candidate code."""
import struct,collections,csv,hashlib,json,math,statistics as stats,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
assert __debug__, 'run without -O'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def rows(f):return list(csv.DictReader((R/f).read_text().splitlines()))
def lines(f):return (R/f).read_text().splitlines()
def replay():
    root=R/'replay'
    table=[];counts=collections.Counter()
    direct={sha(f) for f in (R/'direct/artifacts').glob('*.metallib')}
    for p in sorted((root/'raw').glob('*/manifest.json')):
        data=json.loads(p.read_text())
        _,label,first,second,n,*cases=data['argv']
        assert p.parent.name==label
        for name,expected in data['libs'].items():
            assert sha(root/'artifacts'/(name+'.metallib'))==expected,(name,p)
        assert not data.get('direct') or data['direct'] in direct,p
        for case in cases:
            d=p.parent/case
            rec=json.loads((d/'report.json').read_text())
            assert rec['synthetic'] and rec['device']=='Apple M5 Pro',d
            mat='dxil' in rec['runs']
            baseline='dxil' if mat else 'original'
            edge=case.startswith('layout-edge-')
            kind=('edge' if edge else 'numeric') if mat else 'lighting'
            counts[kind]+=1
            if not mat:
                assert rec['match'],d
            base=sha(d/(baseline+'.bin'))
            for k,x in rec['runs'].items():
                times=[1000*t for t in x['samples_ms']]
                assert len(times)==int(n) and all(math.isfinite(t) and t>0 for t in times),d
                equal=base==sha(d/(k+'.bin'))
                if not equal:
                    counts[k+' differences']+=1
                    assert k=='half4' and case in ['wide-64-1536-128','layout-edge-random'],(d,k)
                if mat:
                    assert x['stable'] and x['diff']['guards_intact'],(d,k)
                    if not edge:
                        assert x['diff']['nonfinite']==0 and x['diff']['changed']==int(not equal),(d,k)
                else:assert x['changed']==0,(d,k)
                med=stats.median(times)
                table.append((label,case,first if k==baseline else second if k=='candidate' else k,k,n,round(med,4),equal,rec['match'],kind))
            if not rec['match']:
                assert edge or (case=='wide-64-1536-128' and rec['runs']['half4']['diff']['changed']==1),d
    assert table
    with (root/'raw/summary.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('label case library mode samples median_us exact_vs_slot_1 aggregate_match fixture'.split())
        w.writerows(table)
    print('Replay reports',dict(counts),'mode records',len(table))
def native():
    probes=lines('agx/raw/corpus.log')+lines('agx/raw/heldout.log')
    swaps=lines('agx/raw/swaps.log')
    assert len(probes)==115 and len(swaps)==66 and all(l.endswith(' PASS') for l in swaps)
    for line in probes:
        name,size,h=line.split()
        f=R/'agx/artifacts/corpus'/(name+'.bin')
        assert f.stat().st_size==int(size) and sha(f)==h,name
    labels=lines('agx/raw/regions.log')
    assert len(labels)==115 and all(l.endswith(' ok') for l in labels)
    cross=rows('agx/raw/cross.csv')
    assert len(cross)==123 and all(r['g17g']==r['g17s'] for r in cross)
    miss=[r['name'] for r in cross if r['runtime']!=r['g17s']]
    assert len(miss)==1 and miss[0].startswith('9a6e'),miss
    identity=rows('msc/raw/stages.csv')
    assert len(identity)==7 and all(r['roundtrip_equal']=='True' for r in identity)
    print(len(probes),'probes,',len(swaps),'swaps,',len(cross),'target pairs, runtime mismatch',miss,len(identity),'identity controls')
def conversion():
    for f in ['msc/raw/four.csv','msc/raw/reverse.csv','air/raw/edge.csv']:
        res=rows(f)
        assert len(res)==56,(f,len(res))
        for r in res:
            assert int(r['errors'])==(11176 if 'unsafe' in r['path'] else 0),(f,r)
    print('Conversion checks passed, including expected bare fptrunc failures')
def full_programs():
    table=rows('msc/raw/joined.csv')
    assert len(table)==770 and all(r['status']=='ok' for r in table)
    panel=rows('msc/raw/panel.csv')
    assert len(panel)==28 and all(int(r['main_B'])>0 for r in panel)
    cases={'gfx':dict(uint=3,logic=2,chain=2,float=2,fma=2,rne=3,widen=2,rtz=1,arithmetic=2),
           'exceptional':dict(mixed=4,round=4,split=4)}
    for label,items in cases.items():
        for n,count in items.items():
            d=R/'direct/raw'/label/n
            data=rows(d/'samples.csv')
            status=(R/'direct/artifacts/full'/(n+'.status')).read_text()
            assert (status=='accepted')==(n not in ('rtz','arithmetic'))
            assert len(data)==count*14
            assert len(set(r['path'] for r in data))==count
            for r in data:
                err=32720 if n=='widen' else 5609 if n in ('mixed','split') and '.bare.' in r['path'] else 0
                assert int(r['errors'])==err and float(r['us'])>0,(n,r)
            base=(d/'1.out').read_bytes()
            assert len(base)==4<<20
            for j in range(2,count+1):
                cmp=(d/f'{j}.out').read_bytes()
                if j==4 and n in ('mixed','split'):
                    a,b=[memoryview(buf).cast('I') for buf in (base,cmp)]
                    assert [sum(x!=y for x,y in zip(a[k::4],b[k::4])) for k in range(4)]==[2841,0,2768,0]
                else:assert base==cmp,(n,j)
            if n=='widen':
                for h,u in enumerate(struct.unpack_from('<65536I',base)):
                    val=struct.unpack('<e',struct.pack('<H',h))[0]
                    assert u==(0x7fc00000 if math.isnan(val) else struct.unpack('<I',struct.pack('<f',val))[0])
    for label,mode,n in [('uses','immediate',170),('packedUses','packed2',192)]:
        log=json.loads((R/f'replay/artifacts/{mode}.decisions.json').read_text())
        assert len(log)==208 and sum(r['replace'] for r in log)==n
        for case,expected in [('round',4),('mixed',0),('split',2)]:
            d=R/'direct/raw'/label/case
            assert (d/'1.out').read_bytes()==(d/'5.out').read_bytes()
            log=json.loads((R/f'direct/artifacts/full/{case}.{mode}.decisions.json').read_text())
            assert sum(r['replace'] for r in log)==expected
    print('770 emitter checks, 28 archives, 10 full direct translations, 2 fallbacks and 3 observability controls passed')
def demand():
    assert sha(R/'replay/artifacts/dselect.dxil')==sha(R/'replay/artifacts/demand-off.dxil')
    assert sha(R/'replay/artifacts/packed2.metallib.archive.bin')==sha(R/'replay/artifacts/demand.metallib.archive.bin')
    for case,n in [('round',5),('mixed',5),('split',5),('arithmetic',3),('rne',4)]:
        d=R/'direct/raw/demand'/case
        assert sha(d/'1.out')==sha(d/f'{n}.out')
        checks=[r for r in rows(d/'samples.csv') if r['path'].endswith('.demand.metallib')]
        assert len(checks)==14 and all(int(x['errors'])==0 for x in checks)
    base={r['hash']:r for r in rows('msc/raw/joined.csv') if int(r['f16'])}
    data=rows('msc/raw/demand-count.csv')
    assert len(data)==len(base)==217
    assert {r['hash'] for r in data}==set(base)
    assert all(base[r['hash']]['f16']==r['signed']==r['f16'] for r in data)
    assert sum(int(r['removed']) for r in data)==1261
    panel=rows('msc/raw/demand-panel.csv')
    assert len(panel)==20
    for a,b in zip(panel[::2],panel[1::2]):
        assert a['hash']==b['hash'] and a['threads']==b['threads'] and a['tg']==b['tg']
        assert (a['hash256']==b['hash256'])==(a['removed']=='0')
        assert int(a['air_nan'])-int(b['air_nan'])==int(a['removed'])
        for r in (a,b):
            assert r['hash256']==sha(R/'msc/artifacts/demand-panel'/(r['hash']+'-'+r['variant']+'.metallib.archive.bin'))
    print('Tagged pass matched archived AIR candidate, 5 controls, 217 live counts, 10 paired archives')
def composition():
    for case in ('serial','mac','short','long','pack','escape','feedback','expose'):
        d=R/'direct/raw/composed'/('probe_'+case)
        assert sha(d/'1.out')==sha(d/'2.out')==sha(d/'3.out')
        data=rows(d/'samples.csv')
        assert len(data)==42 and all(r['errors']=='0' for r in data)
        for ext in ('.dxil','.metallib.archive.bin'):
            left,right=[R/'direct/artifacts/full'/('probe_'+case+'.'+v+ext) for v in ('signed','demand')]
            assert (sha(left)==sha(right))==(case in ('pack','escape'))
    print('8 composed shader programs match stock, 2 byte-identical controls')
def fields():
    a=R/'agx/artifacts/operands'
    for label,count in [('fma',64),('fma-held',200),('fma-displaced',32),('fma-extra',41)]:
        table=rows('agx/raw/'+label+'-corpus.csv')
        assert len(table)==count
        for r in table:
            assert r['hash']==sha(a/(r['name']+'.bin'))
            for k in ('whole','dyadic'):
                assert sha(a/(r['name']+'.'+k+'.out'))==r[k]
    assert len(rows('agx/raw/fpview.csv'))==264
    for label,count in [('fma-swaps',37),('fpview-swaps',24),('store-field',22),('mask-swaps',36)]:
        assert len(rows('agx/raw/'+label+'.csv'))==count
    fused=rows('agx/raw/fused.csv')
    assert len(fused)==64 and all(x['fused_mismatches']=='0' and x['separate_mismatches']=='64' for x in fused)
    for tag,count,miss in [('hold',32,'unrecognized'),('adjusted',32,'ok'),('extra',41,'ok')]:
        res=rows('agx/raw/fpview-'+tag+'.csv')
        assert len(res)==count and all(r['status']==miss for r in res)
    for name,num,misses in [('diagnostic',129,523),('context',60,0)]:
        data=rows('agx/raw/mask-'+name+'.csv')
        assert len(data)==num and sum(int(x['branch_miss']) for x in data)==misses
        for x in data:
            assert x['guards']=='0' and min(int(x['branch_miss']),int(x['full_miss']))==0
            filename=x.get('name',x.get('probe'))+'.'+x.get('data',x.get('dataset'))+'.out'
            assert sha(a/filename)==x['hash']
    print('337 FMA forms, 119 field/selector trials, 189 divergent-mask cases checked')
def sweep():
    data=rows('msc/raw/float-scan.csv')
    assert len(data)==512*3
    for k,r in enumerate(data):
        assert int(r['chunk'])==k//3 and int(r['variant'])==1+k%3
        assert int(r['first'],16)==(k//3)<<23
        assert r['errors']==r['guard_errors']=='0'
    for j in (255,511):
        assert all(r['lastout']=='7fc00000' for r in data[3*j:3*j+3])
    print('All 2^32 f32 inputs checked on 3 paths')
if __name__=='__main__':
    replay()
    native()
    conversion()
    full_programs()
    demand()
    sweep()
    composition()
    fields()
