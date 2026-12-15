"""Exact comparison between orders. Check guard, thread id, nonzero payloads, and finite values."""
from slice_memory import *
from mask_check import names,read,statistics,math
def data(p):
    v=read(p)
    assert v[-256:]==b'\xff'*256
    u=memoryview(v[:-256]).cast('I')
    assert all(x==i for i,x in enumerate(u[3::4]))
    return u
def check(labels,dest,standard=True):
    folders=[r/label for label in labels]
    first=folders[0]
    if len(folders)>1:assert names(first)==names(folders[1])[::-1]
    diffs=Counter()
    with (r/dest).open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('label case mode bytes nonzero different us paired_pct'.split())
        for folder in folders:
            modes=names(folder)
            assert read(folder/'table.bin')==read(first/'table.bin')
            assert (folder/'run.log').is_file()
            series=defaultdict(dict)
            for row in csv.DictReader((folder/'times.csv').open()):
                t=series[int(row['case']),modes[int(row['mode'])]]
                assert int(row['trial']) not in t
                t[int(row['trial'])]=float(row['us'])
            hashes={row['mode']:row for row in csv.DictReader((folder/'hashes.csv').open())}
            assert set(hashes)==set(modes)
            for k in modes:
                archive=folder/(k+'.metallib.archive')
                body=Path(str(archive)+'.bin')
                assert sha(body)==hashes[k]['native']==sha(first/body.name)
                assert sha(archive)==hashes[k]['archive'] and sha(slice_dir/(k+'.metallib'))==hashes[k]['metallib']
            assert len(series)==12*len(modes)
            for case in range(12):
                source=read(first/f'input-{case}.bin')
                assert source==read(folder/f'input-{case}.bin')
                ref=data(first/f'output-{case}-{names(first).index("union")}.bin')
                assert len(ref)*8==len(source)
                floats=ref.cast('B').cast('f')
                assert all(math.isfinite(x) for x in floats),(folder,case)
                nonzero=sum(x!=0. for i,x in enumerate(floats) if i%4!=3)
                if standard and case==9:assert not nonzero
                if standard and case==10:assert nonzero
                for i,k in enumerate(modes):
                    saved=data(folder/f'output-{case}-{i}.bin')
                    assert len(saved)==len(ref)
                    bad=0 if saved==ref else sum(x!=y for x,y in zip(saved,ref))
                    diffs[k]+=bad
                    assert saved==data(first/f'output-{case}-{names(first).index(k)}.bin')
                    times=series[case,k]
                    assert sorted(times)==list(range(1,2 if 'probe' in folder.name else 13)) and min(times.values())>0
                    ratio=statistics.median(100*(v/series[case,'union'][t]-1) for t,v in times.items())
                    size=(folder/(k+'.metallib.archive.bin')).stat().st_size
                    w.writerow([folder.name,case,k,size,nonzero,bad,round(statistics.median(times.values()),3),round(ratio,2)])
    print(dest,len(series)*len(folders),'saved comparisons, mismatched words',dict(diffs))
    for k,v in diffs.items():
        if k=='unguarded':assert v>0
        else:assert v==0,(k,v)
if __name__=='__main__':
    check(['slice-probe'],'slice-probe.csv')
    check(['slice-fwd','slice-rev'],'slice-main.csv')
