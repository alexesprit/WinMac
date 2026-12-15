"""Run the previously admitted four layouts with one library per route."""
from fc_archive import *
import inspect
data=fc/'grid'
log=logs/'grid'
def driver(trace):
    s=md.driver(trace)
    s=once(s,'#include "archive.h"','#include "archive.h"\n#include "fc_loading.h"')
    s=once(s,'    NSMutableDictionary<NSNumber*,id<MTLTexture>> *images=',r'''    id<MTLLibrary> lib=nil;
    NSMutableDictionary<NSNumber*,id<MTLTexture>> *images=''')
    s=once(s,'        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];',
       r'''        if(i%5==0){
            lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
            verifyLayout(lib);
        }''')
    return once(s,'        d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];',
                '        d.computeFunction=withLayout(lib,int(i%5)-1);')
def build(task,h):
    md.host('audit',h)
    if task=='run':
        for p in data,log:p.mkdir(exist_ok=True)
    private=mx.fd.family.index(h)%2
    records=[]
    for trace,label in enumerate(['plain','trace']):
        p=data/(label+'.mm');exe=data/(label+str(private))
        assign(task,p,driver(trace))
        if task=='run' and not exe.exists():
            sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2',f'-DSTUDY_PRIVATE={private}',
                   '-I',root/'replay/src','-I',src,'-I',mx.mix,p,mx.mix/'libkeys.a',
                   '-framework','Metal','-framework','Foundation','-framework','Security','-liconv','-o',exe],check=True)
        records.append([private,trace,sha(p),sha(src/'fc_loading.h'),sha(mx.mix/'libkeys.a'),sha(exe)])
    save(log/f'host-{private}.csv','private trace source loading keys host',records,task)
def runner():
    # Retain all admission and output checks. The 5 paths per route now
    # contain identical libraries. Native comparisons depend on the key.
    s=inspect.getsource(md.execute)
    s=once(s,'    pipeline=diagnostic if trace else member',
                 '    pipeline=lambda h,stage,b:filename(h,stage,trace)')
    s=once(s,'expected_cpu=mix/','expected_cpu=original_mix/')
    s=once(s,'pg.sections(q)','pg.sections(case(q,requested))')
    s=once(s,'    assert len(picks)==20',"""    assert len(picks)==20
    assert message.count('layout 1 42 33 0')==2""")
    ctx=dict(vars(md),original_mix=mx.mix,mix=data,rawmix=log,case=case,filename=filename)
    exec(compile(s,'<single-library host check>','exec'),ctx)
    return ctx['execute']
def panel(task,h,action):
    build('audit',h)
    archive('audit',h)
    mx.ready('audit',h)
    if action=='pilot':
        runner()(task,h,'trace',0);return
    assert action in ('plain','trace')
    checks=[]
    for b in range(4):checks+=runner()(task,h,action,b)
    assert len(checks)==40
    save(log/(h+'-'+action+'-verify.csv'),md.format_fields,checks,task)
if __name__=='__main__':
    task,action,*ids=sys.argv[1:]
    assert task in ('audit','run')
    if task=='run' and action!='build':held=mx.combo.lock()
    for h in mx.subset(ids):
        if action=='build':build(task,h)
        else:panel(task,h,action)
