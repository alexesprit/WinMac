"""Request keyed and empty specializations. Save strict native components and times."""
from fc_edit import *
pg=mx.pg
def build(task):
    p=fc/'panel'
    if task=='run' and not p.exists():
        sp.run(['xcrun','clang','-O2','-fobjc-arc',src/'fc_panel.m','-framework','Metal','-framework','Foundation','-o',p],check=True)
    save(logs/'panel.csv','host header panel archive',[[sha(f)for f in
        [src/'fc_panel.m',src/'fc_loading.h',p,root/'replay/src/archive.h']]],task)
def folder(p):return fc/p.stem,logs/p.stem
def case(p,b):return folder(p)[0]/('key'+str(b))
def specialized(task,p,shape,keys):
    dest,rec=folder(p)
    times=rec/'times.csv'
    config=[str(fc/'panel'),str(p),*map(str,shape),str(dest),*map(str,keys)]
    stamp=json.dumps([config,sha(p),sha(fc/'panel')])
    if task=='run' and not (rec/'command.json').exists():
        dest.mkdir(exist_ok=True);rec.mkdir(exist_ok=True)
        assign(task,rec/'command.json',stamp)
        with times.open('x')as out,(rec/'run.log').open('x')as err:
            sp.run(config,check=True,stdout=out,stderr=err,timeout=120)
    assign('audit',rec/'command.json',stamp)
    assert 'layout 1 42 33 0' in (rec/'run.log').read_text()
    data=rows(times)
    assert [int(r['key'])for r in data]==keys
    assert all((r['simd'],r['tg'])==('32','0')for r in data)
    bins=[case(p,b).with_suffix('.archive')for b in keys]
    if task=='run'and not (rec/'extract.log').exists():
        result=sp.check_output([root/'agx/scripts/extract',*bins])
        assign(task,rec/'extract.log',result)
    for b,file in zip(keys,bins,strict=True):
        item=case(p,b)
        m=pg.sections(item)
        assert lp.ac.u.native_path(item).read_bytes()==m['main'] and file.read_bytes().count(m['main'])==1
    return data
def compare(p,b,ref):
    target=case(p,b)
    a=pg.sections(target);z=pg.sections(ref)
    same=[int(a[k]==z[k])for k in ('main','prefix','__GPU_METADATA','relocs')]
    naive=sum(x!=y for x,y in zip(a['main'],z['main'])) if len(a['main'])==len(z['main']) else -1
    return [sha(p),sha(ref),sha(target.with_suffix('.archive')),sha(lp.ac.u.native_path(target)),
            sha(lp.ac.u.native_path(ref)),len(a['main']),len(z['main']),len(a['prefix']),len(z['prefix']),*same,naive]
fields='library ref archive main prior bytes old prefix pre_old same_main same_pre same_md same_rel positions'
def archive(task,h):
    gather('audit',h)
    data=[]
    for stage in mx.compilers:
        for diag,fn in enumerate([mx.member,mx.diagnostic]):
            p=filename(h,stage,diag)
            requests=[-1,0,1,2,3]
            special=specialized(task,p,[8,4,1],requests)
            for b in requests:
                rec=compare(p,b,fn(h,stage,b))
                print(h[:4],stage,diag,b,*rec[5:],flush=True)
                data.append([stage,diag,b,*rec])
    save(logs/(h+'-native.csv'),'stage diagnostic key '+fields,data,task)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run':held=mx.combo.lock()
    build(task)
    for h in mx.subset(ids):archive(task,h)
