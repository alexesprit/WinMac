"""Select between multiple valid synthetic reduction bodies for the same AIR function."""
from library_path import *
def controls(x):
    x['wrong']=dest/'rmin.archive'
    assert x['wrong'].read_bytes().count(mains['rmin'])==1
    for method in ('url','data'):
        for source0 in ('flat','device-rmin','device-rmax'):
            for mode in ('strict','plain'):
                yield source0,method,mode,'wrong'
                for kind in ('device','packaged','thin'):
                    for op in ('rsum','rmin','rmax'):
                        yield source0,method,mode,kind+'-'+op
def pairs(x):
    x['wrong']=dest/'rmin.archive'
    for source0 in ('flat','device-rmin'):
        for left,right in [('device-rmin','device-rmax'),('device-rmin','packaged-rmax'),
                           ('thin-rmax','packaged-rmin'),('device-rmax','thin-rmin'),
                           ('wrong','device-rmax'),('wrong','thin-rmin')]:
            for a,b in [(left,right),(right,left)]:
                for mode in ('strict','plain','save'):yield source0,'url',mode,a,b
def inspect(task,key):
    results=rows(raw/(key+'.csv'))
    agg=Counter()
    for r in results:
        seq=[k.split('-')[1] for k in r['explicit'].split() if k!='wrong']
        out=r['output']
        if not seq:
            outcome=out;group='miss'
        else:
            group='singleton' if len(r['explicit'].split())==1 else 'one' if len(seq)==1 else 'both'
            outcome='first' if seq[0]==out else 'second' if seq[-1]==out else out
        agg[group,r['option'],outcome]+=1
    print(key,agg)
    save(raw/(key+'-summary.csv'),'matches mode observed count',[[*k,v] for k,v in sorted(agg.items())],task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    build('audit')
    for key in steps:
        panel(task,key,{'controls':controls,'pairs':pairs}[key])
        inspect(task,key)
