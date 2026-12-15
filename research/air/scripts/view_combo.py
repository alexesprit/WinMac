"""Test interaction of pre-DXIL conditional lookups and post-AIR format edge specialization."""
from view_summary import *
import view_native as vn
import view_build as vb

def branches(h):
    a,r=stems(h)
    return a/'prefix',r/'prefix'
def parent(h,stage):
    p=lp.pd.library(h+'-all',stage)
    ll=branches(h)[0]/'msc.ll' if stage=='msc' else p.parent/(h+'-all-rt-final.ll')
    return p,ll
def prefixed(h,stage,mode):
    return parent(h,stage)[0] if mode=='orig' else branches(h)[0]/(stage+'-'+mode+'.metallib')
def prepare(task,h):
    guard('audit',h)
    orig=rows(stems(h)[1]/'matches.csv')
    for d in branches(h):
        if task=='run':d.mkdir(exist_ok=True)
    saved=[]
    for stage in compilers:
        p,ll=parent(h,stage)
        if stage=='msc':
            text=lp.typed(lp.unwrap(p.read_bytes()))
            assert Proof(text).body==Proof((p.parent/(h+'-all-typed.original.ll')).read_text()).body
            if task=='run' and not ll.exists():ll.write_text(text)
            assert ll.read_text()==text
        text=ll.read_text()
        choices=choose(h,text)
        by=Counter((x[2],x[3],*x[4],x[5]) for x in choices)
        expected=Counter((r['op'],r['mode'],int(r['root']),int(r['bias']),int(r['slot'])) for r in orig if r['stage']==stage)
        assert by==expected,(h,stage,by-expected,expected-by)
        miss=Counter(x[-1] for x in Proof(text).pairs() if x[-1]!='ok')
        assert sum(miss.values())==3
        keys=[h,stage,sha(p),sha(ll)]
        print(h,stage,len(choices),miss,flush=True)
        saved.extend([*keys,*k,test,op,mode,*off,i,element] for k,test,op,mode,off,i,element in choices)
    write(branches(h)[1]/'matches.csv','hash stage library air pred t f sign op mode root bias slot element',saved,task)
def inherit(fn,task,h):
    # Private experiment-local function namespace. Reference modules stay untouched.
    scope=dict(fn.__globals__,stems=branches,source=parent,file=prefixed)
    FunctionType(fn.__code__,scope)(task,h,['clean','all'])
def inputs_for(h,stage,form):
    if form=='factor':
        arms={'base':file(h,stage,'clean'),'view':file(h,stage,'all'),
              'prefix':prefixed(h,stage,'clean'),'both':prefixed(h,stage,'all')}
        pairs=[('base','view','view'),('base','prefix','prefix'),('prefix','both','more-view'),
               ('view','both','more-prefix'),('base','both','combined')]
    else:
        assert form=='unmodified'
        arms={'base':file(h,stage,'orig'),'prefix':prefixed(h,stage,'orig'),
              'clean':prefixed(h,stage,'clean'),'both':prefixed(h,stage,'all')}
        pairs=[('base','prefix','prefix'),('prefix','clean','cleanup'),('clean','both','more-view'),
               ('prefix','both','total-view'),('base','both','combined')]
    return arms,pairs
def tag(form,stage):return 'prefix-'+form+'-'+stage
def device(task,h,labels,form):
    guard('audit',h)
    for label in labels:
        for stage in compilers:
            pool,pairs=inputs_for(h,stage,form)
            cohort(task,h,label,pool,tag(form,stage),pairs)
if __name__=='__main__':
    task,action,subset,*labels=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run' and action in ('native','factor','unmodified'):guard0=lock()
    for h in target_set(subset):
        if action=='proof':prepare(task,h)
        elif action=='build':inherit(vb.build,task,h)
        elif action=='native':inherit(vn.native,task,h)
        else:
            assert labels and set(labels)<=set(labels0)
            device(task,h,labels,action)
