"""Does crossing the next source group cause loss of literal-only witnesses?"""
from lane_pool import *
def jobs():
    for e,k,delta,y in controls():
        if k==0 and delta==64 and len(starts(e)[0])>=2:
            yield e,y,shifted(e,k,-delta)
def probe(task):
    rows=[];tests=[]
    for e,up,down in jobs():
        _,q,off,areas,ok=matches(e,0,64,up)
        orig,r,lower,fields,fit=matches(e,0,-64,down)
        assert off==lower
        n=starts(e)[1][0];check_outputs(e,down,0,n)
        rows.append([e.name,n,up.name,down.name,int(ok),int(fit),json.dumps(fields)])
        if fit:tests.append(exchange(task,'ordered',e,down,'__GPU_METADATA',orig,r,['__GPU_METADATA']))
    save(logs/'grid-order-comparison.csv','name n upward downward positive negative fields',rows,task)
    save(logs/'grid-order-swaps.csv',spec,tests,task)
    print(Counter((x[4],x[5]) for x in rows))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    generate(task,'grid-order',[z for _,_,z in jobs()])
    probe(task)
