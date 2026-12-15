"""Use the private PR58 scope runner and PR68/71 lighting checks as before."""
from attr_capture import *
from types import FunctionType
import writer_pr as previous
def replay(task,labels):
    gl=dict(vars(previous),out=study,raw=logs)
    for fn in (previous.submit,previous.read):
        gl[fn.__name__]=FunctionType(fn.__code__,gl,argdefs=fn.__defaults__)
    for label in labels:
        name='hair' if label=='hair' else 'mat'
        a,b={'fold0':('neither','loop-nolsr'),'fold1':('nofold','right'),
             'loop0':('neither','nofold'),'loop1':('loop-nolsr','right'),
             'hair':('loop-nolsr','right')}[label]
        arms=[path(name,p) for p in (a,b)]
        result=[]
        for rev in (0,1):
            pairs=gl['submit'](task,label+'-'+str(rev),name,rev,88 if name=='mat' else 104,arms.copy())
            for tag,case,n,x,y,count,nonfinite,same,overall,changed,payload,report in pairs:
                if rev:x,y=y,x
                result.append([name,label,a,b,rev,case,x,y,round(100*(y/x-1),3),
                               count,nonfinite,same,overall,changed,payload,report])
        u.save(logs/(label+'-pr.csv'),'key contrast original modified reverse case original_us modified_us pct size nonfinite same overall changed_reference payload report',result,task)
if __name__=='__main__':replay(sys.argv[1],sys.argv[2:] or ['fold0','fold1','loop0','loop1','hair'])
