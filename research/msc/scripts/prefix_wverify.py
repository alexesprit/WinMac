"""Summarize archived observer results separately from intact measurements."""
from prefix_wdevice import *
from collections import Counter,defaultdict
def summarize(mode,policy):
    builds=set();rows=[];exits=Counter();programs_seen=defaultdict(set)
    for h in subject(policy):
        cpu=table(watch/(h+'-'+policy+'-host.csv'))
        device=table(watch/(h+'-'+policy+'-device.csv'))
        assert len(device)==4*len(cpu)
        for group in cpu:
            label=group['case']
            panel=[q for q in device if q['label']==label]
            assert len(panel)==4
            buf,total=expected(h,policy,label)
            assert int(group['words'])==total
            seq=struct.unpack('<32768I',buf)
            active=Counter(seq[lane*128] for lane in range(32) if seq[lane*128]!=seed)
            if policy=='word':
                v,num=active_site(h,label)
                assert total==16 and len(active)==1 and sum(active.values())==16
                programs_seen[h,v].update(active.keys())
                exits[label]+=total
            else:
                v=-1
                exits[label]+=total
            for q in panel:
                assert q['err290']==q['err292']==q['overlaps']=='0'
                assert group['sha290']==q['sha290'] and group['sha292']==q['sha292']
                i=json.loads((watch/q['name']/'run.json').read_text())['libs'].index(q['kind'])
                assert buf==(watch/q['name']/f'gpu-{i}-290.bin').read_bytes()
                builds.add((h,q['kind'],q['native']))
            rows.append([h,label,v,total,len(active),sum(active.values()),group['sha290'],group['sha292']])
    assert len(builds)==4*len(subject(policy))
    if policy=='word':
        assert len(programs_seen)==45
        for (h,v),values in programs_seen.items():
            assert {0x3f800000,0x3e800000}<=values and ((0 in values)==(v==targets(h)[1]))
    print(policy,'programs',len(subject(policy)),'builds',len(builds),'device',len(rows)*4,'words',sum(exits.values()),exits)
    summary(mode,'watch/checked-'+policy,'hash label site words unique nonseed sha290 sha292',rows)
active_site=active
if __name__=='__main__':
    for policy in sys.argv[2:]:summarize(sys.argv[1],policy)
