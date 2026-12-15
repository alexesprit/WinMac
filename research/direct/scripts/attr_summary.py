"""Check cross-panel identities, build timing summaries separately from replay logs."""
from attr_capture import *
from statistics import median
from collections import defaultdict
panels='control loop fold groups block symbols split pointer map oldloop'.split()
def summary(task):
    data=defaultdict(dict)
    for name in panels:
        for r in u.rows(logs/(name+'-native-all.csv')):
            v=data[r['key']]
            assert r['variant'] not in v
            v[r['variant']]=r
    assert sum(map(len,data.values()))==275
    details=[]
    selected=['mat','hair','resolve','gather','sibling','resolve-msc','gather-msc','sibling-msc']
    for key,j in data.items():
        def match(k,l,field='main'):return j[k][field]==j[l][field]
        if 'apple-orig' in j:
            assert match('apple-orig','apple-copy')
            assert all(match('apple-'+q,'apple-'+q+'-anon') for q in ['copy','closed','lsr'])
            assert match('apple-orig','apple-closed')==(key!='mat-current')
            assert not match('apple-closed','apple-lsr')
        if key not in selected:continue
        for side in ('left','right'):assert match(side,side+'-control')
        if key!='mat':
            assert match('left','left-strict') and match('right','right-permit')
            assert match('left-plain','left-strict-plain') and match('right-decl','right-pair')
        if key.endswith('-msc'):assert match('left','left-no-int')
        if 'omit-pure' in j:assert match('left-plain','omit-pure') and match('left','omit-memory')
        if key!='gather-msc':
            assert match('neither','loop-nolsr')==match('nofold','right')==(key!='mat')
        assert match('onlyargs','unnamed') and match('onlyvalues','unnamed')
        assert match('onlyblocks','neutral') and match('rename','neutral')
        assert not match('neutral','unnamed')
        if 'unnamed-meta' in j:
            assert match('unnamed-plain','unnamed-meta')
            if key!='mat':
                for item in ['view-words','view-both','view-reprint','view-back']:
                    assert match('neither',item) and match('neither',item,'prefix')
                assert match('unnamed-meta','view-duplicate') and match('unnamed-meta','view-swap')
            else:assert match('neither','unnamed-meta')
        for k,v in j.items():
            pairs=['left','right','unnamed','loop-nolsr','neither']
            flags=[int(match(k,q,f)) if q in j else '' for f in ('main','prefix') for q in pairs]
            details.append([key,k,*[v[t] for t in ('bytes','f0','f14','main','prefix')],*flags])
    u.save(logs/'identities.csv','key variant bytes f0 f14 main prefix '+' '.join(f+'_'+q for f in ('main','prefix') for q in pairs),details,task)
    comparisons=[]
    for name in ['loop-rt','views-rt']:
        p=logs/name
        for phase in ['1','256']:
            x=[v for f in p.glob('*/*-'+phase+'.csv') for v in u.rows(f)]
            assert len(x)==(44 if phase=='1' else 88)
            assert all(v['err290']==v['err292']==v['overlaps']=='0' for v in x)
        data=[v for f in p.glob('*.csv') for v in u.rows(f)]
        assert len(data)==(60 if name=='loop-rt' else 88)
        groups=defaultdict(list)
        for v in data:
            if name=='loop-rt':
                fam='Gather' if v['hash'].startswith('776d') else 'Resolve'
                arm=v['stage']
            else:
                fam=v['hash'][:4];arm='cast reuse' if v['stage'].endswith('_dup') and 'dup-' not in v['stage'] else 'word vs byte'
            groups[fam,arm].append(v)
        for (family,arm),items in groups.items():
            d=[float(v['change']) for v in items]
            e=[100*(float(v['writer_us'])/float(v['original_us'])-1) for v in items]
            comparisons.append([name,family,arm,len(d),sum(x<0 for x in d),sum(int(v['wins']) for v in items),round(median(d),5),min(d),max(d),
                                sum(x<0 for x in e),round(median(e),5)])
    u.save(logs/'effects.csv','test family comparison pairs faster wins paired min max medians_faster median_ratio',comparisons,task)
    print(*comparisons,sep='\n')
if __name__=='__main__':summary(sys.argv[1])
