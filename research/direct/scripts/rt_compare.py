"""Hash-based audit of retained archive-level evidence for complete RT graphs."""
from rt_batch import *
import statistics as st
sys.path.insert(0,str(root/'agx/scripts'))
from distance import offsets
labels='bytes edges backwards range_error calls loads samplers fma convert simd shuffle ballot grad sample gather read write atomic'.split()
def counts(ll,buf):
    calls=collections.Counter(re.findall(r'\bcall [^@\n]+@air\.([^(]+)\(',ll))
    def count(prefix):return sum(v for k,v in calls.items() if k.startswith(prefix))
    edges=list(offsets(buf))
    return [len(buf),len(edges),sum(pc>target for pc,target in edges),sum(not 0<=target<len(buf) for pc,target in edges),
        count(''),ll.count(' = load '),ll.count('load %struct._sampler_t '),count('fma.'),count('convert.'),
        count('simd_'),count('quad_shuffle'),count('simd_ballot'),sum(v for k,v in calls.items() if '_grad.' in k),
        count('sample_'),count('gather_'),count('read_texture'),count('write_texture'),count('atomic.global.')]
def audit():
    build=table('build.csv');graph=table('graphs.csv');arch=table('archive.csv')
    assert set(build)==set(graph)==set(arch)==set(rows) and len(arch)==131
    with (r/'stages.csv').open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow(['hash','family','samplers_static','source',*labels])
        for h,q in rows.items():
            b,g,z=build[h],graph[h],arch[h]
            assert g['ssa']==sha(a/(h+'.ssa')) and g['roothash']==sha(file(h,'.root'))==sha(a/(h+'.root'))
            assert b['ll']==sha(a/(h+'-rt-final.ll'))
            assert b['lib']==z['lib']==sha(a/(h+'-rt.metallib'))
            main=a/(h+'-rt.metallib.archive.bin')
            assert z['native']==sha(main)
            assert z['width']=='32' and z['tg']=='0'
            assert q['nativehash']==sha(file(h,'.metallib.archive.bin')) and q['libhash']==sha(file(h,'.metallib'))
            assert q['dxhash']==sha(file(h,'.dxil'))
            before=file(h,'-typed.original.ll').read_text()
            after=(a/(h+'-rt-final.ll')).read_text()
            assert sigs(before)==sigs(after)
            for stage,code,blob in [('msc',before,file(h,'.metallib.archive.bin')),('direct',after,main)]:
                w.writerow([h,q['family'],g['samplers'],stage,*counts(code,blob.read_bytes())])
def report():
    seq=list(csv.DictReader((r/'stages.csv').open()))
    for family in ['Gather','Resolve']:
        pairs=[(x,y) for x,y in zip(seq[::2],seq[1::2]) if x['family']==family]
        assert all(x['hash']==y['hash'] and y['source']=='direct' for x,y in pairs)
        print(family,len(pairs))
        for name in labels:
            q=[(int(x[name]),int(y[name])) for x,y in pairs]
            print(name,sum(x for x,y in q),sum(y for x,y in q),'up',sum(y>x for x,y in q),'down',sum(y<x for x,y in q))
            if name=='bytes':print('median ratio',st.median(y/x for x,y in q))
if __name__=='__main__':
    if 'audit' in sys.argv:audit()
    report()
