"""Read the saved AIR-shape experiments. All variants should equal HLSL pass1."""
from mask_check import *
from collections import defaultdict
def check(dirs,output):
    assert names(dirs[0])==names(dirs[1])[::-1]
    baseline=base/'mask-fwd'
    diffs=0
    with (base/output).open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('run case mode bytes different us paired_pct'.split())
        for folder in dirs:
            samples=defaultdict(dict)
            for row in csv.DictReader((folder/'times.csv').open()):
                tag=names(folder)[int(row['mode'])]
                samples[int(row['case']),tag][int(row['trial'])]=float(row['us'])
            assert read(folder/'table.bin')==read(baseline/'table.bin')
            for case in range(9):
                assert read(folder/f'input-{case}.bin')==read(baseline/f'input-{case}.bin')
                ref=read(baseline/f'output-{case}-2.bin')
                for i,tag in enumerate(names(folder)):
                    obs=read(folder/f'output-{case}-{i}.bin')
                    assert obs[-256:]==b'\xff'*256 and len(obs)==len(ref)
                    bad=0 if obs==ref else sum(x!=y for x,y in zip(memoryview(obs).cast('I'),memoryview(ref).cast('I')))
                    diffs+=bad
                    orig=samples[case,tag.split('_')[0]+'_'+tag.split('_')[1] if tag.startswith('maskmodel_') else tag]
                    times=samples[case,tag]
                    assert len(times)==12 and min(times.values())>0
                    ratio=statistics.median(100*(v/orig[t]-1) for t,v in times.items())
                    binary=Path(json.loads((folder/'programs.json').read_text())[i]).name+'.archive.bin'
                    code=read(folder/binary)
                    assert code==read(dirs[0]/binary)
                    w.writerow([folder.name,case,tag,len(code),bad,round(statistics.median(times.values()),3),round(ratio,2)])
    print(len(samples)*len(dirs),'saved comparisons, mismatched words',diffs)
    assert diffs==0
if __name__=='__main__':check([base/'model-fwd',base/'model-rev'],'mask-models.csv')
