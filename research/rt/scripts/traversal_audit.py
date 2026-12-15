from traversal import *
def check():
    serieslist=list(csv.DictReader((r/'series.csv').open()))
    assert len(serieslist)==131 and {x['hash'] for x in serieslist}==set(hot)
    for info in serieslist:
        h=info['hash']
        for ext,tag in [('.dxil','dxhash'),('.metallib','libhash'),('.metallib.archive.bin','nativehash')]:
            assert sha(file(h,ext))==info[tag]
        assert file(h,'-typed.original.ll').is_file()
    print('131 pipelines',Counter(x['family'] for x in serieslist))
    allrows=list(csv.DictReader((r/'traversal.csv').open()))
    def phase(ir):return [x for x in allrows if x['ir']==ir]
    assert Counter((x['hash'],x['kind']) for x in phase('dxil'))==Counter((x['hash'],x['kind']) for x in phase('air'))
    left=[]
    why=Counter()
    with (r/'mask-loops.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('hash family reduce bit decision'.split())
        for x in phase('dxil'):
            if x['kind']!='broadcast':continue
            reason=('no-direct-test' if x['direct_gate']=='0' else
                'descriptor' if int(x['uniform_indices']) else 'collective' if int(x['extra_collectives']) else
                'sample' if int(x['samples']) else 'inspect')
            why[reason]+=1
            if reason=='inspect':left.append(x['hash'])
            w.writerow([x['hash'],x['family'],x['reduce'],x['bit'],reason])
    print(why,len(set(left)),'hashes to inspect')
    assert why==dict(inspect=85,descriptor=69,collective=21,**{'no-direct-test':279}) and len(set(left))==53
    air=[x['hash'] for x in phase('air') if x['kind']=='broadcast' and x['direct_gate']=='1' and x['extra_collectives']==x['samples']=='0']
    assert Counter(air)==Counter(left)
    assert any(x['bit']=='%45751' and x['uniform_indices']=='10' and x['hash'].startswith('9a6e') for x in phase('dxil'))
    print('AIR screen equivalent by hash, reproduced 10 marked handles on 9a6e')
if __name__=='__main__':check()
