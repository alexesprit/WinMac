"""Compare two independent stock PSOs against two loads of the displaced heap."""
from place_grid import *
def meanpair(x,y):return [(a+b)/2 for a,b in zip(x,y,strict=True)]
def checks(task,h,case,mask,private,rev,sets,arm='msc',alt='heap',trials=12):
    def select(h,label):return library(h,arm,alt if label=='copy' else label)
    names=['stock',alt,'base','copy']
    label=f'-ctrl-{arm}-{alt}-{sets}'
    t,first,rec,tag=checked(h,case,mask,private,task,rev,trials,sets,label,names,select)
    for a,b in [('stock','base'),(alt,'copy')]:
        p=sections(select(h,a));q=sections(select(h,b))
        assert all(p[k]==q[k] for k in ['main','prefix','__GPU_METADATA','relocs'])
    for z in (t,first):
        z['original']=meanpair(z['stock'],z['base'])
        z['changed']=meanpair(z[alt],z['copy'])
    data=[]
    for a,b in [('stock','base'),(alt,'copy'),('stock',alt),('base','copy'),('original','changed')]:
        v=[100*(x/y-1) for x,y in zip(t[b],t[a],strict=True)]
        data.append([h,mask,private,rev,sets,arm,a,b,fd.med(t[a]),fd.med(t[b]),fd.relative(t[b],t[a]),
                     fd.relative(first[b],first[a]),sum(z<0 for z in v),min(v),max(v),sha(rec/'times.csv')])
    save(rec/'pairs.csv',fields,data,task)
    print(tag,*[r[10] for r in data],flush=True)
    return data
def test(task,arm,alt,sets,keys):
    build('audit');fd.model.build('audit')
    data=[]
    assert arm in arms and alt in modes[1:] and sets in [1,8]
    for h,case,mask,private in fd.panels():
        if keys and h[:4] not in keys:continue
        for rev in [0,1]:data+=checks(task,h,case,mask,private,rev,sets,arm,alt)
    assert data
    if not keys:save(ledger/f'controls-{arm}-{alt}-{sets}.csv',fields,data,task)
if __name__=='__main__':
    task,arm,alt,num,*keys=sys.argv[1:]
    test(task,arm,alt,int(num),keys)
