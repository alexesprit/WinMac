"""Test independent origin sets. No dependence on a shader name inside the pass."""
from sign_gather import *
pick=art/'subset-compiler'
exe=pick/'target/release/examples/vote_emit'
def build(task):
    if task=='run' and not pick.exists():
        shutil.copytree(tree,pick,ignore=shutil.ignore_patterns('target'))
    file=pick/pb.relative/'bitcode/study_views.rs'
    base=(src/'study_views.rs').read_text()
    marker='        let origins = sites.iter()'
    body=(src/'view_choose.inc').read_text()
    assert base.count(marker)==1
    new=base.replace(marker,''.join('        '+line+'\n' for line in body.splitlines())+marker)
    if task=='run' and not exe.exists():
        file.write_text(new)
        with (gr/'subset-build.log').open('x')as out:
            sp.run(['cargo','build','--release','--offline','-p','winmac-shader','--example','vote_emit'],
                   cwd=pick,check=True,stdout=out,stderr=out)
    assert file.read_text()==new
    write(gr/'subset-build.csv','source key exe',[[sha(file),sha(file.with_name('view_key.rs')),sha(exe)]],task)
    print('subset compiler',sha(exe),flush=True)
extra={'list':[(5,32)],'rgba':[(4,160)]}
full=[h for h in cohort if fd.model.layout(h)[1]]
def asset(h,name):
    stage,kind=name.split('-')
    if kind in extra:return library(h,stage,'off',kind)
    return source(h,name)
def keytext(request):return ','.join(f'{root}/{bias}'for root,bias in request)
def issue(task,h,pickset,snap,test,tag,prefix='off'):
    old=os.environ.get('STUDY_VIEW_ORIGINS')
    fn=bind(emit,tree=pick,compiler=exe)
    try:
        os.environ['STUDY_VIEW_ORIGINS']=pickset
        return fn(task,h,'both',prefix,snap,test,tag)
    finally:
        if old is None:del os.environ['STUDY_VIEW_ORIGINS']
        else:os.environ['STUDY_VIEW_ORIGINS']=old
def emit_set(task):
    build('audit');probe('audit')
    dataset=[]
    for h in full:
        snap=logs/(h+'-gather.snapshot')
        edit=lambda slot:store(task,h,'use-'+str(slot),snap.read_text().replace(f'word {slot} 2147483648',f'word {slot} 0'))
        for name,request in extra.items():
            used,other,hits=(273,21,1) if name=='list' else (21,273,2)
            base=None
            for label,mod,miss in [('',snap,False),('-unused',edit(other),False),('-changed',edit(used),True)]:
                path,t,seen,summary,same=issue(task,h,keytext(request),snap,mod,'key-'+name+label)
                assert same==miss and ('view fallback' in t)==miss
                assert summary==[(3,hits,1)] and len(seen)==3
                assert 'view subset 1 '+str(hits)+'\n' in t
                if not miss:
                    assert 'view changed '+str(hits)+'\n' in t
                    assert re.findall(r'^view key (\d+) (\d+) 1$',t,re.M)==[tuple(map(str,request[0]))]
                    if base is None:base=path
                    for ext in ['.ssa','.dxil']:
                        assert sha(path.with_suffix(ext))==sha(base.with_suffix(ext))
                assert calls(path)==[3 if miss else 3-hits,3,0,0]
                dataset.append([h,name,label or 'normal',hits,int(miss),sha(mod),sha(path),sha(path.with_suffix('.ssa'))])
        for label,selection in [('all','4/160,5/32'),('invalid','5/32,7/0'),('twice','4/160,4/160'),('blank','')]:
            file,t,_,_,same=issue(task,h,selection,snap,snap,'select-'+label)
            assert same==(label!='all')==('view selection refused' in t)
            if not same:
                for ext in ['.ssa','.dxil']:assert sha(file.with_suffix(ext))==sha(art/(stem(h,'off')+ext))
            dataset.append([h,'both',label,0 if same else 3,int(same),sha(snap),sha(file),sha(file.with_suffix('.ssa'))])
    write(gr/'selected.csv','hash selection test sites fallback input dxil ssa',dataset,task)
def native(task):
    fn=bind(lp.ac.archive,logs=gr)
    data=[]
    for h in full:
        for kind in extra:
            key=stem(h,'off',kind)
            dx=art/(key+'.dxil')
            n=calls(dx)
            t=(art/(key+'.dxil.dis')).read_text()
            assert n==[len(re.findall(r'call [^@\n]*@dx\.op\.buffer'+op+r'\.'+ty+r'\(',t))
                for op in ('Load','Store') for ty in ('f32','i32')]
            assert n==[2 if kind=='list' else 1,3,0,0]
            for stage in compilers:
                p=asset(h,stage+'-'+kind)
                base=asset(h,stage+'-base')
                ir=art/(key+('-typed.original.ll' if stage=='msc' else '-rt-final.ll'))
                stats=detail(ir.read_text())
                assert stats[:4]==n,(h,stage,n,stats)
                info=fn(task,p,['8','4','1'])
                assert info[1:3]==[32,0]
                before=pg.sections(base)
                props=pg.examine(p,before)[:-1]
                assert info[4:8]==[props[4],props[6],props[9],props[5]]
                before=pg.examine(base,before)[4:10]
                data.append([h,stage,kind,sha(dx),sha(p),sha(ir),*stats,*info[:4],*info[8:],*props,*before])
                print(h[:4],stage,kind,n,*before,'->',*props[4:10],flush=True)
    write(gr/'selected-native.csv','hash stage kind dxil lib air fr ir fw iw fence barrier branches loads stores archive simd tg main_hash prefix_hash nrelocs obj same_main same_pre same_md same_reloc bytes prefix f0 f1 f3 f14 fives md orig_bytes orig_prefix orig_f0 orig_f1 orig_f3 orig_f14',data,task)
def selected(task,h,case,mask,private,rev):
    tags=['msc-base','direct-list','msc-rgba','direct-same','msc-key',
          'direct-base','msc-list','direct-rgba','msc-same','direct-key']
    times,gpu,rec,tag=checked(h,case,mask,private,task,rev,10,8,'-choose',tags,asset)
    out=[]
    for stage in compilers:
        a,b,c,d,e=[stage+'-'+v for v in ('base','same','list','rgba','key')]
        assert sha(asset(h,a))==sha(asset(h,b))
        for series in times,gpu:
            series['mid']=[(x*y)**0.5 for x,y in zip(series[a],series[b],strict=True)]
        for u,v,name in [(a,b,'noise'),('mid',c,'list'),('mid',d,'rgba'),('mid',e,'key'),
                         (c,e,'add-rgba'),(d,e,'add-list')]:
            changes=[100*(j/i-1) for i,j in zip(times[u],times[v],strict=True)]
            out.append([h,case,mask,private,rev,stage,name,fd.med(times[u]),fd.med(times[v]),
                       fd.relative(times[v],times[u]),fd.relative(gpu[v],gpu[u]),sum(q<0 for q in changes),
                       min(changes),max(changes),sha(rec/'times.csv')])
    write(rec/'pairs.csv',fields,out,task)
    print(tag,[(r[5],r[6],r[9])for r in out if not r[6].startswith('add-')],flush=True)
    return out
def measure(task,keys):
    emit_set('audit');native('audit');capture('audit')
    rows=[]
    for h,case,mask,private in fd.panels():
        if h not in full or (keys and h[:4] not in keys):continue
        for rev in (0,1):rows+=selected(task,h,case,mask,private,rev)
    assert rows
    if not keys:write(gr/'selected-pairs.csv',fields,rows,task)
def report(task):
    from statistics import median
    data=rows(gr/'selected-pairs.csv')
    assert len(data)==144
    base={(r['hash'],r['mask'],r['rev'],r['stage']):float(r['change'])for r in rows(gr/'pairs.csv')if r['name']=='key'}
    result=[]
    for stage in compilers:
        for subset in ('all','idle','active',*full):
            for name in ('noise','list','rgba','key','add-list','add-rgba'):
                rows1=[r for r in data if r['name']==name and r['stage']==stage and
                      subset in ('all',r['hash'],'active' if int(r['mask']) else 'idle')]
                def nums(k):return [float(r[k])for r in rows1]
                changes=nums('change')
                cases={}
                for row,v in zip(rows1,changes,strict=True):
                    cases.setdefault((row['hash'],row['mask']),{})[row['rev']]=v
                assert all(set(d)=={'0','1'}for d in cases.values())
                earlier=[base[r['hash'],r['mask'],r['rev'],stage]for r in rows1]
                row=[stage,subset,name,len(changes),median(changes),median(nums('gpu')),median(abs(v)for v in changes),
                    sum(q<0 for q in changes),sum(max(p.values())<0 for p in cases.values()),
                    min(changes),max(changes),sum(nums('wins')),median(nums('before')),median(nums('after')),
                    sum(v*w>0 for v,w in zip(changes,earlier)) if name=='key' else '']
                print(*row,flush=True)
                result.append(row)
    write(gr/'selected-summary.csv','stage subset contrast orders median gpu absolute wins both min max trials before after agree_single',result,task)
if __name__=='__main__':
    task,action,*keys=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run' and action in ('native','device'):held=combo.lock()
    if action=='build':build(task)
    elif action=='emit':emit_set(task)
    elif action in compilers:route(task,action,[stem(h,'off',k)for h in full for k in extra])
    elif action=='native':native(task)
    elif action=='device':measure(task,keys)
    elif action=='summary':report(task)
    else:raise ValueError(action)
