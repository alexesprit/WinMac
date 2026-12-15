"""Matched direct AIR controls. Same-archive byte pairs estimate timing noise."""
from attr_rt import *
from statistics import median
arms={'byte':'unnamed-meta','word':'view-words','byte_dup':'view-duplicate','word_dup':'view-both'}
def fetch(h,tag):return path(keys[h],arms[tag])
def pair(samples):
    for a,b in [('byte','word'),('byte_dup','word_dup'),('byte','byte_dup'),('word','word_dup')]:
        x=samples[a];y=samples[b]
        assert min(x+y)>0 and len(x)==len(y)==11
        d=[100*(j/i-1) for i,j in zip(x,y)]
        yield [a+'-'+b,median(x),median(y),round(median(d),4),sum(v<0 for v in d)]
def run(task):
    key='views-rt'
    for d in (study/key,logs/key):
        if task=='run':d.mkdir(exist_ok=True)
    env=dict(vars(wr),out=study,raw=logs,writer=key,library=fetch,arms=list(arms),pair=pair)
    resolve=wr.bind(wr.resolve,env)
    data=[]
    for h,cases in wr.r.labels.items():
        for label in cases:
            rows=resolve(task,h,label)
            print(h[:4],label,[v[-3] for v in rows],flush=True)
            data+=rows
    u.save(logs/key/'pairs.csv','hash profile order stage original_us writer_us change wins timehash',data,task)
if __name__=='__main__':run(sys.argv[1])
