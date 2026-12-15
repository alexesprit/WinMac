"""Re-evaluate the preserved incomplete and successful middle traces."""
from prefix_paths import *
def probes(mode):
    co.buildtap(mode,False);co.collect(mode,a_hash,'positive',False)
    co.buildtap(mode);co.collect(mode,a_hash,'positive')
    rows=[]
    for case,rc in [('positive',0),('lower',0),('mask',8),('layer',2),('sentinel',0),('bit15',0),('triple',0),
                    ('class',0),('different',0),('inside',0),('visibility',8),('visibility0',0),('visibility1',0)]:
        q,status=explore(mode,a_hash,case)
        assert status==rc
        text=(q/'cpu.log').read_text()
        if rc==8:assert 'handle-type (0 7 1033)' in text
        if rc==2:assert 'bad=48' in text and 'nonfinite-sample' in text and 'sampling form' in text
        if not rc:assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
        counts=visits(q) if rc!=8 else {}
        rows.append([case,rc,*[counts.get(k,'') for k in targets(a_hash)],sha(q/'input.cfg'),sha(q/'cpu.log')])
        print(*rows[-1][:5])
    for case,ranges in [('mask',[(51626,51646),(51640,52126)]),
                         ('sentinel',[(4979,4979),(10959,10962),(49655,49656),(50656,50678)])]:
        for lo,hi in ranges:co.tap(mode,a_hash,case,lo,hi)
    summary(mode,'middle/outcomes','case status first second third input trace',rows)
def words(mode):
    out=[]
    for label in allcases:
        host=table(domain/f'host-{label}.csv');device=table(domain/f'device-{label}.csv')
        assert len(host)==len(programs())==15 and len(device)==60
        for rec in host:
            h=rec['hash']
            live,num=active(h,label)
            assert [int(rec[k]) for k in ('block','count','lanes','unique')]==[live,num,16,1]
            vals=[row for row in device if row['hash']==h]
            assert len(vals)==4 and all(row['err290']==row['err292']==row['overlaps']=='0' and
                row['sha290']==rec['sha290'] and row['sha292']==rec['sha292'] for row in vals)
            out.append([label,h,live,num,rec['values'],rec['sha290'],rec['sha292']])
    assert len({(row[1],row[2]) for row in out})==45
    print('middle',Counter((row[0],row[4]) for row in out))
    summary(mode,'domain/complete','case program site count word sha290 sha292',out)
if __name__=='__main__':
    for action in sys.argv[2:]:{'probes':probes,'words':words}[action](sys.argv[1])
