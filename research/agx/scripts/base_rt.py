"""Join the localized coefficient windows with actual resource layout records."""
from base_alias import *
def compare(task):
    folder=base.parent/'air'
    cases0=read(folder/'raw/loop/expand/spans.csv')
    data=[];seen={}
    for row in cases0:
        if row['tag']!='orig':continue
        h,k=row['hash'],row['arm']
        if (h,k) not in seen:
            p=folder/'artifacts/loop'/h/(k+'-closed.metallib.archive.obj')
            d=pp.info(p);md=d['__GPU_METADATA']
            direct=view(md)
            setup=[entry(md,t) for t in records(md)]
            seen[h,k]=sha(p),direct,setup
        dig,direct,setup=seen[h,k]
        _,_,_,off,_=next(t for t in setup if t[0]==3)
        vals={2*(off+t[2]):t[1] for t in direct}
        f,=json.loads(row['bases'])
        data.append([h,k,row['ordinal'],row['source'],f,row['count'],dig,int(f in vals),
                     json.dumps(vals),json.dumps(direct),json.dumps(setup)])
    save(logs/'base-rt.csv','hash arm ordinal source candidate count object direct mapping vector setup',data,task)
    print('layouts',len(seen),'positions',len(data),Counter((x[4],x[7]) for x in data))
if __name__=='__main__':compare(sys.argv[1])
