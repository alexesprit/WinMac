"""Strict reload test, rotating and reversing two pairs with equal archived code."""
from bank_lib import *
import bank_time
def source_library():
    s=bank_time.source_clock()
    start=s.index('        auto source=')
    stop=s.index('        auto d=[MTLComputePipelineDescriptor',start)
    return s[:start]+'''        NSURL *url=[NSURL fileURLWithPath:[prefix stringByAppendingString:@".metallib"]];
        auto lib=[dev newLibraryWithURL:url error:&error];check(lib!=nil,error);
'''+s[stop:]
ls=logs/'imported'
ls.mkdir(exist_ok=True)
clock_env=dict(vars(bank_time),source_clock=source_library,timer=dest/'import-clock',ts=ls)
for fn in [build_clock,run_panel,measure]:clock_env[fn.__name__]=FunctionType(fn.__code__,clock_env,argdefs=fn.__defaults__)
def report(task,g,nums,title):
    data=[]
    for n in nums:
        tags=variants(n)
        for r in [0,1]:
            names=tags[::-1] if r else tags
            t=ls/f'{title}-{n}-{g}-{r}.csv'
            samples=read(t)
            time={name:[float(x['us']) for x in samples if int(x['trial']) and names[int(x['index'])]==name] for name in names}
            a,b,c,d=tags
            for z,i,j in [('c',a,b),('d',c,d)]:
                time[z]=[(x+y)*.5 for x,y in zip(time[i],time[j])]
            for i,j in [(a,b),(c,d),(a,c),(b,d),('c','d')]:
                x=time[i];y=time[j];assert len(x)==len(y)==11
                delta=[100*(v/u-1) for u,v in zip(x,y)]
                data.append([n,g,r,i,j,median(x),median(y),round(median(delta),4),sum(v<0 for v in delta),min(delta),max(delta),sha(t)])
            print('comparison',n,r,[(x[3],x[4],x[7]) for x in data[-5:]],flush=True)
    save(ls/f'{title}-{g}-pairs.csv','words groups reverse src dst old new change wins min max trace',data,task)
def compare(task,g,nums=primary,title='ablation'):
    clock_env['measure'](task,title,g,nums,variants(0),lib_example)
    report(task,g,nums,title)
if __name__=='__main__':
    task,action=sys.argv[1:]
    if action=='build':clock_env['build_clock'](task)
    else:compare(task,int(action))
