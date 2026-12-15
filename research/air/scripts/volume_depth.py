"""Keep shader, total voxels, storage and mode fixed. Vary only early vs late work."""
from volume_family import *
def cases():
    for order in ['msc','msc-random']:
        for case in ['base','short','mid2','full']:
            for rev in [0,1]:
                yield f.g,case,0,1,'msc',rev,8,order
def summary(mode):
    data=[]
    for h,case,mask in sorted({(h,c,m) for h,c,m,*_ in cases()}):
        table,env=proof(h,case,mask)
        events=[e for t in table.values() for e in t]
        for phase in [0,1]:
            lengths=[hi-lo for k,lo,hi,_ in events if k==phase]
            data.append([case,phase,len(lengths),sum(lengths),min(lengths,default=0),max(lengths,default=0),len(set(lengths))])
        assert sum(x[3] for x in data[-2:])==3570*68
    f.store_table(r/'depth-events.csv','input late ranges voxels min max distinct',data,mode)
    pairs=[]
    for row in f.read(r/'depth.csv'):
        if row['build']=='msc':continue
        group=row['tag']
        base=next(k for k in f.read(r/'depth.csv') if k['tag']==group and k['build']=='msc')
        pairs.append([row[k] for k in ['input','order','rev','build']]+
                     [base['us'],row['us'],row['paired'],row['stage'],row['wins']])
    f.store_table(r/'depth-delta.csv','input order rev build stock us paired stage wins',pairs,mode)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='build':setup(cases)
    else:
        run_panels(mode,cases,'depth')
        summary(mode)
