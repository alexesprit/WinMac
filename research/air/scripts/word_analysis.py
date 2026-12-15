"""Join synthetic host read intervals with native changes and per-order timings."""
from word_device import *
def probe(h,case):
    cfg,=[r for r in rows(stems(h)[1]/'commands.csv') if r['case']==case and r['groups']=='256']
    old=lp.pd.dest/cfg['source']
    assert cfg['config']==sha(old/'input.cfg')
    acc=lp.pd.access((old/'cpu.log').read_text())
    counts=[]
    for i in [67,95]:
        read,writes,low,high=acc[i]
        assert writes==0 and (low,high)==(0,32)
        counts.append(read)
    return counts
def links(task):
    data=[]
    for h in lp.targets:
        originals=rows(stems(h)[1]/'native-clean-all.csv')
        edited=rows(storage(h)[1]/'native-repeated-other-both.csv')
        for s in compilers:
            parent,=[r for r in originals if r['mode']=='all' and r['stage']==s]
            for m in modes:
                now,=[r for r in edited if r['stage']==s and r['mode']==m]
                assert int(now['bytes'])-int(parent['bytes'])==int(now['delta'])
                row=[h,s,m,now['delta'],int(now['f14'])-int(parent['f14']),int(now['relocs'])-int(parent['relocs'])]
                for case in labels0[:2]:
                    pairs=rows(storage(h)[1]/s/(case+'-pairs.csv'))
                    ab=[r for r in pairs if r['contrast']==m]
                    assert [r['order']for r in ab]==['a','b']
                    a,b=[float(v['paired']) for v in ab]
                    data.append([*row,case,*probe(h,case),a,b,median([a,b])])
    write(raw/'effects.csv','hash stage mode bytes f14 relocs case r67 r95 forward reverse median',data,task)
    for s in compilers:
        for m in modes:
            sample=[v for v in data if v[1:3]==[s,m]]
            changes=[v[-1] for v in sample]
            sizes=[int(v[3]) for v in sample[::2]]
            print(s,m,'median',round(median(changes),3),'smaller main',sum(i<0 for i in sizes),median(sizes),
                  'both win',sum(max(v[-3:-1])<0 for v in sample),'both lose',sum(min(v[-3:-1])>0 for v in sample),
                  'smaller slower',sum(int(v[3])<0 and min(v[-3:-1])>0 for v in sample),
                  'larger faster',sum(int(v[3])>0 and max(v[-3:-1])<0 for v in sample))
if __name__=='__main__':
    task,=sys.argv[1:];assert task in ('run','audit')
    links(task)
