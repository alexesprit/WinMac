"""Audit the local measurement bundle without executing candidate code."""
import collections,csv,hashlib,json,math,statistics as stats,sys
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
if __name__=='__main__':
    replay()
    native()
    conversion()
