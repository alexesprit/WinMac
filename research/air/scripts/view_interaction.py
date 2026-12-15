"""Factorial contrast with the original per-case CPU active-site witness."""
from view_combo import *

def strata(h,case):
    row,=[x for x in rows(lp.pd.dest/f'host-{case}-256.csv') if x['hash']==h]
    return [int(row[f]) for f in ('active','visits','saved')]
def interaction(task,h,stage,case):
    code=tag('factor',stage)
    loc=stems(h)[1]/code
    entries=rows(loc/(case+'-device.csv'))
    pairs=rows(loc/(case+'-pairs.csv'))
    for order in ['a','b']:
        d=loc/next(v['name'] for v in entries if v['order']==order)
        manifest=json.loads((d/'run.json').read_text())
        src=rows(d/'device.csv')
        data={k:{int(x['trial']):float(x['us']) for x in src if int(x['index'])==i and int(x['trial'])}
              for i,k in enumerate(manifest['libs'])}
        assert set(data)=={'base','view','prefix','both'} and all(len(v)==11 for v in data.values())
        effects={}
        for i in range(1,12):
            base,view,prefix,both=[data[key][i] for key in ('base','view','prefix','both')]
            effects[i]=(100*(view/base-1),100*(both/prefix-1),100*((both/prefix)/(view/base)-1))
        delta=[v[2] for v in effects.values()]
        for key,k in [('view',0),('more-view',1)]:
            row,=[r for r in pairs if r['order']==order and r['contrast']==key]
            assert float(row['paired'])==median(v[k] for v in effects.values())
        yield [h,stage,case,order,*strata(h,case),median(delta),sum(x<0 for x in delta),min(delta),max(delta),sha(d/'device.csv')]
def assemble(task,form,subset,labels):
    targets=target_set(subset)
    allrows=[];cross=[]
    for stage in compilers:
        code=tag(form,stage)
        items=timing(targets,code,labels)
        allrows.extend(group(code,items,labels))
        if subset=='panel':
            for count in [0,1,2]:
                chosen=[v for v in items if strata(v['hash'],v['case'])[0]==count]
                if not chosen:continue
                present=[k for k in labels if any(r['case']==k for r in chosen)]
                allrows.extend(group(code+'-'+str(count),chosen,present))
        if form=='factor':
            for h in targets:
                for label in labels:cross.extend(interaction(task,h,stage,label))
            vals=[r[7] for r in cross if r[1]==stage]
            print('interaction',stage,len(vals),median(vals),sum(x<0 for x in vals))
    stem='combo-'+form+'-'+subset+'-'+'-'.join(labels)
    write(log/(stem+'.csv'),fields,allrows,task)
    if cross:write(log/(stem+'-interaction.csv'),'hash stage case order active visits saved interaction wins low high sha',cross,task)
if __name__=='__main__':
    task,form,subset,*labels=sys.argv[1:]
    assert task in ('run','audit') and labels and form in ('factor','unmodified')
    assemble(task,form,subset,labels)
