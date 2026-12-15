"""Run only changed native pairs in the existing user-provided replay infrastructure."""
from attr_replay import *
from statistics import median
pairs={
 'base': ('mat-current','apple-orig','apple-closed',20),
 'reduce': ('mat-current','apple-closed','apple-lsr',20),
 'srv': ('mat-srv','apple-closed','apple-lsr',72),
 'hairclosed': ('hair-msc','apple-closed','apple-lsr',112),
 'votes': ('hair-votes','apple-closed','apple-lsr',112),
 'labels': ('hair','unnamed','neutral',112),
 'repeat': ('hair','loop-nolsr','right',112),
}
def transfer(task,keys):
    gl=dict(vars(previous),out=study,raw=logs)
    for fn in (previous.submit,previous.read):gl[fn.__name__]=FunctionType(fn.__code__,gl,argdefs=fn.__defaults__)
    data=[]
    for label in keys:
        key,x,y,n=pairs[label]
        name=key.split('-')[0]
        files=[path(key,t) for t in (x,y)]
        assert u.identify(files[0])[0]!=u.identify(files[1])[0]
        rows=[]
        for rev in (1,0):
            tag=f'pair-{label}-{rev}'
            for keytag,case,n0,a,b,c,bad,equal,ok,changed,digest,report in gl['submit'](task,tag,name,rev,n,files.copy()):
                if rev:a,b=b,a
                assert int(n0)==n
                rows.append([key,label,x,y,rev,case,n,a,b,round(100*(b/a-1),4),c,bad,equal,ok,changed,digest,report])
        data+=rows
        fields='key test before after reverse case samples before_us after_us pct size nonfinite equal overall changed_reference payload report'
        u.save(logs/('pair-'+label+'.csv'),fields,rows,task)
        print(label,[(x[5],x[9]) for x in rows if x[5] in ['full','multi','wide-64-1536-128']],flush=True)
    if keys==list(pairs):u.save(logs/'transfer.csv',fields,data,task)
if __name__=='__main__':transfer(sys.argv[1],sys.argv[2:] or list(pairs))
