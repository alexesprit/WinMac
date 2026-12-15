"""Write the unseen split predictions before device compilation."""
from lane_shapes import *
def expected(n,step,bias):
    assert n>=1 and step>=1 and bias>=0
    buckets=itertools.groupby(range(bias,bias+n),lambda j:j//(step&-step))
    return [len(list(seq)) for _,seq in buckets]
def unseen():
    for st in (5,12,18,24,40,48,56,64,80,96,128,160,192,224,240,252,254,256):
        for bias in (1,3,13,29,30,31,61,95,125,126,127,129):
            assert bias+st*63+4<=16384
            yield gather(4,st,bias)
    for st in (24,48,64,96,128,192,224):
        for bias in (1020,1021,1022,1023,1024,1025):
            yield gather(4,st,bias)
def before(task):
    seen={e.name for e in [*panel(),*new_shapes(),*training_set()]}
    plan=[]
    for e in unseen():
        assert e.name not in seen;seen.add(e.name)
        _,st,bias=e.name.split('-')
        if task=='run':assert not e.path('metal').exists()
        plan.append([e.name,sha(e.text.encode()),st,bias,json.dumps(expected(4,int(st),int(bias)))])
    save(logs/'grid-plan.csv','name source step offset predicted',plan,task)
    print('planned',len(plan),sha(logs/'grid-plan.csv'))
def after(task):
    before('audit')
    generate(task,'grid-blind',unseen())
    rows=[]
    for e,plan in zip(unseen(),read(logs/'grid-plan.csv'),strict=True):
        assert e.name==plan['name']
        b=sections(e)['main']
        w=windows(b)
        actual=[count(v) for _,v in w]
        rows.append([e.name,plan['predicted'],json.dumps(actual),int(actual==json.loads(plan['predicted'])),' '.join(v.hex() for _,v in w)])
    save(logs/'grid-blind-result.csv','name predicted observed exact candidates',rows,task)
    print(Counter(x[3] for x in rows))
if __name__=='__main__':
    task,part=sys.argv[1:];assert task in ('run','audit')
    {'plan':before,'test':after}[part](task)
