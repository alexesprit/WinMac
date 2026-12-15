"""Freeze complete text predictions from previously seen prototypes before running new PSOs."""
from select_index import *
matrix=list(itertools.product(types0,range(3)))
def blind():
    all0=list(range(16))
    for op,via in matrix:
        for bit in [1,2,4,8]:
            yield op,via,'xor'+str(bit),[i^bit for i in all0],all0,'full'
        yield op,via,'random',[(11*i+7)%16 for i in all0],[(3*i+9)%16 for i in all0],'full'
        yield op,via,'backdecl',all0,all0[::-1],'full'
        yield op,via,'holes',[13,2,15,8],[15,13,8,2],'dense'
        yield op,via,'unused',[13,2,15,8],all0[::-1],'dense'
        yield op,via,'reuse',[15,0,4,15],all0,'dense'
        yield op,via,'single',[11],all0,'first'
def predict(op,via,label,o,k,base):
    z=info(ident(op,via,base))
    b=bytearray(z['main']);hits=list(candidates(b))
    assert len(hits)==len(o) and [x[2] for x in hits]==list(range(len(o)))
    for (pc,h,r),slot in zip(hits,o):
        b[pc+5]=(b[pc+5]&240)|sorted(set(o)).index(slot)
    return bytes(b),z['prefix']
def plan(task):
    data=[]
    for job in blind():
        op,via,label,o,k,base=job
        tag=ident(op,via,label)
        if task=='run' and not (logs/'forecast.csv').exists():assert not (lab/(tag+'.obj')).exists()
        b,p=predict(*job)
        data.append([op,via,label,tag,base,json.dumps(o),json.dumps(k),digest(b),digest(p),digest(model(op,o))])
    save(logs/'forecast.csv','op via label key base order keep main prefix output',data,task)
def score(task):
    data=[]
    for job,row,new in zip(blind(),rows(logs/'forecast.csv'),rows(logs/'blind.csv'),strict=True):
        assert row['key']==new['key'] and row['output']==new['output']
        z=info(row['key']);main=z['main']
        b,p=predict(*job)
        delta=[j for j,(x,y0) in enumerate(zip(b,main)) if x!=y0]
        actual=[x[2] for x in candidates(main)];guess=[x[2] for x in candidates(b)]
        data.append([*job[:3],int(b==main),int(z['prefix']==p),len(main)-len(b),len(delta),
                     int(guess==actual),json.dumps(guess),json.dumps(actual),json.dumps(delta[:12])])
    save(logs/'score.csv','op via label main prefix bytes diffs ranks predicted actual offsets',data,task)
    print(Counter((x[2],x[3],x[4],x[7]) for x in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='plan':plan(task)
        elif step=='test':
            plan('audit')
            batch2(task,'blind',(j[:-1] for j in blind()))
            score(task)
        else:raise ValueError(step)
