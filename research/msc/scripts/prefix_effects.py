"""Summarize per-program paired changes, preserving all order observations."""
from prefix_device import *
def analysis(mode,key):
    pairs=table(dest/f'paired-{key}.csv')
    controls={q['hash']:q for q in table(dest/f'host-{key}-256.csv')}
    bodies={(q['name'][:16],q['stage']):q for q in table(panel/'native.csv')}
    assert len(pairs)==4*len(hashes())
    changes=[];results=[]
    for h in hashes():
        control=controls[h]
        for stage in ('msc','direct'):
            case=[r for r in pairs if r['hash']==h and r['stage']==stage]
            assert [r['order'] for r in case]==['a','b']
            x,y=case
            for k in ('active','visits','tail','saved'):
                assert x[k]==y[k]==control[k]
            def value(k):return round(median(float(r[k]) for r in case),4)
            def pair(k):return [float(r[k]) for r in case]
            orig=table(dest/f'device-{key}-check.csv')
            records=[r for r in orig if r['hash']==h and r['kind'].startswith(stage+'-')]
            assert len(records)==2
            old,new=bodies[h,stage]['old_main'],bodies[h,stage]['main']
            assert [r['native'] for r in records]==[old,new]
            changes.append([h,key,stage,int(x['active']),int(x['saved']),int(x['visits']),int(x['tail']),
                    value('parent'),value('new'),value('paired'),*pair('paired'),
                    int(all(v<0 for v in pair('paired'))),int(bodies[h,stage]['dbytes']),int(bodies[h,stage]['df14'])])
    for stage in ('msc','direct'):
        group=[q for q in changes if q[2]==stage]
        for code,subset in [('zero',lambda q:q[3]==0),('single',lambda q:q[3]==1),('double',lambda q:q[3]==2),
              ('active',lambda q:q[3]>0),('no_reads_saved',lambda q:q[3]>0 and not q[4]),
              ('fewer_reads',lambda q:q[4]>0),('double_fixed_reads',lambda q:q[3]==2 and not q[4])]:
            valid=[q for q in group if subset(q)]
            if not valid:continue
            center=lambda i:round(median(q[i] for q in valid),4)
            vals=[q[9] for q in valid]
            row=[key,stage,code,len(valid),center(7),center(8),center(9),center(10),center(11),
                  min(vals),max(vals),sum(v<0 for v in vals),sum(q[12] for q in valid)]
            print(*row,flush=True);results.append(row)
    summary(mode,'effects-'+key,'hash case stage active saved visits tail before after paired a b win_both delta_bytes delta_private',changes)
    summary(mode,'summary-'+key,'case stage subset count before after paired a b min max wins both',results)
if __name__=='__main__':
    for label in sys.argv[2:]:analysis(sys.argv[1],label)
