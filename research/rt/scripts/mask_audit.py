"""Cross-check static selection against stage hashes and new archive bodies."""
from mask_shape import *
from statistics import median
def rows(stem):
    with (r/(stem+'.csv')).open() as f:return list(csv.DictReader(f))
def verify():
    cfg=rows('cfg-validation')
    assert len(cfg)==262 and {(x['hash'],x['ir']) for x in cfg}=={(h,ir) for h in hot for ir in ('air','dxil')}
    print('labels, edges, switches',*[sum(int(x[k]) for x in cfg) for k in ('labels','edges','switches')])
    screen={(h,x['reduce']) for h,xs in accepted().items() for x in xs}
    assert len(screen)==85
    for name in ['mask-effects','mask-guard']:
        table=rows(name)
        assert len(table)==85 and {(x['hash'],x['site']) for x in table}==screen
        if name=='mask-effects':
            assert all(x['roots']==x['entry_roots'] and x['memory_writes']=='0' and x['sync']=='0' for x in table)
            print('loads',sorted({int(x['loads']) for x in table}),'quad',sum(int(x['quad'])>0 for x in table))
        else:assert all(x['decision']=='candidate' for x in table)
    choices=rows('mask-selected')
    assert len(choices)==131 and {x['hash'] for x in choices}==set(hot)
    assert {(x['hash'],site) for x in choices for site in x['sites'].split()}==screen
    for item in choices:
        h=item['hash']
        assert len(item['sites'].split())==int(item['count'])
        assert item['original']==sha(file(h,'.metallib'))
        assert item['candidate']==(sha(a/'mask-panel'/(h+'-lane.metallib')) if item['count']!='0' else item['original'])
    variants=rows('mask-native')
    assert len(variants)==106 and {(x['hash'],x['action']) for x in variants}=={(h,k) for h,_ in screen for k in ('broadcast','lane')}
    deltas=defaultdict(list)
    for item in variants:
        h,tag=item['hash'],item['action']
        lib=a/'mask-panel'/(h+'-'+tag+'.metallib')
        body=Path(str(lib)+'.archive.bin')
        original=file(h,'.metallib.archive.bin')
        assert item['width']=='32' and item['tg_size']=='0'
        assert sha(lib)==item['libhash'] and sha(body)==item['codehash']
        assert str(sha(body)==sha(original))==item['same']
        delta=body.stat().st_size-original.stat().st_size
        assert int(item['delta_bytes'])==delta
        deltas[tag].append(delta)
    for tag,counts in deltas.items():
        print(tag,'min, median, max, grew, equal',min(counts),median(counts),max(counts),sum(x>0 for x in counts),counts.count(0))
if __name__=='__main__':verify()
