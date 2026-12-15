"""Transfer guarded selection to intact Gather with the retained grid host."""
from sign_routes import *
import place_grid as pg
fd=pg.fd
fm=fd.model.fm
cohort=fd.family
gd=art/'gather'
gr=logs/'gather'
def bind(f,**overrides):
    return FunctionType(f.__code__,dict(f.__globals__,**overrides),argdefs=f.__defaults__)
def source(h,name):
    stage,kind=name.split('-')
    assert stage in compilers
    if kind=='key':return library(h,stage,'off')
    assert kind in ('base','same')
    return pg.library(h,stage,'stock')
def check_driver():
    pg.build('audit')
    fd.model.build('audit')
    code=(pg.space/'grid.mm').read_text()
    for text in ['auto shape=MTLSizeMake(8,4,1);','if(idx==999)root[4]=b.gpuAddress;',
                 'memcpy(root,in.root,32);','MTLPixelFormatRGBA32Uint','MTLPixelFormatR32Uint',
                 'h[273]={cb.gpuAddress,classify.gpuResourceID._impl,cb.length};',
                 'h[21]={bits.gpuAddress,view.gpuResourceID._impl,bits.length};','bool split=false;']:
        assert code.count(text)==1,text
def probe(task):
    check_driver()
    cpp=src/'view_gather.cpp';exe=gd/'probe'
    if task=='run' and not exe.exists():
        sp.run(['xcrun','clang++','-std=c++17','-O2','-I',fd.fa,cpp,'-o',exe],check=True)
    results=[]
    for h,case,mask,private in fd.panels():
        m=fd.allcases[case][0]
        file=fm/(h+'.slots')
        _,env=fd.authorize(h,case,mask)
        text=sp.check_output([exe,file,str(m)],env={**os.environ,**env},text=True)
        snap=store(task,h,'gather',text)
        slots=[int(x) for x in re.findall(r'^word (\d+) 2147483648$',text,re.M)]
        assert slots==([21,273] if fd.model.layout(h)[1] else [273])
        assert slots==sorted([int(x) for x,k in (r.split() for r in file.read_text().splitlines()) if k=='10'])
        cpu=fd.model.rm/('wide-'+fd.model.casekey(h,case,mask,1024))/'cpu.log'
        extra=int(re.search(r'\bextra=(\d+)',cpu.read_text().splitlines()[-1])[1])
        assert bool(extra)==bool(mask)
        results.append([h,case,mask,private,extra,len(slots),m,sha(cpp),sha(exe),sha(file),sha(snap),sha(cpu)])
    write(gr/'snapshots.csv','hash case mask private extra slots mode source probe layout snapshot cpu',results,task)
def prepare(task):
    probe(task)
    data=[]
    for h in cohort:
        snap=logs/(h+'-gather.snapshot')
        def want(_h,mode):
            assert _h==h and mode=='both'
            return Counter({('read',5,32):1,**({('read',4,160):2} if fd.model.layout(h)[1] else {})})
        run=bind(check,expected=want)
        z=run(task,h,'off','both',snap,snap,'key-both')
        assert z[12:16]==[0,z[4],0,0],z
        p=art/(stem(h,'off')+'.ssa')
        assert p.read_text().splitlines()[0]=='compute 8 4 1 0 32'
        data.append(z)
    write(gr/'emit.csv',header,data,task)
def verify_all(task):
    data=[]
    for h in cohort:
        key=stem(h,'off')
        dx=art/(key+'.dxil')
        n=calls(dx)
        t=(art/(key+'.dxil.dis')).read_text()
        assert n==[len(re.findall(r'call [^@\n]*@dx\.op\.buffer'+op+r'\.'+ty+r'\(',t))
            for op in ('Load','Store') for ty in ('f32','i32')]
        for stage in compilers:
            f=source(h,stage+'-key')
            path=art/(key+('-typed.original.ll'if stage=='msc' else '-rt-final.ll'))
            stats=detail(path.read_text())
            assert stats[:4]==n,(h,stage,n,stats)
            data.append([h,stage,sha(dx),sha(f),sha(path),*stats])
            print(h[:4],stage,stats,flush=True)
    write(gr/'ir.csv','hash arm dxil library air fr ir fw iw fence barrier branches loads stores',data,task)
def capture(task):
    data=[]
    fn=bind(lp.ac.archive,logs=gr)
    for h in cohort:
        assert pb.rows[h]['geometry']=='8x4x1'
        for stage in compilers:
            p=source(h,stage+'-key');o=source(h,stage+'-base')
            info=fn(task,p,['8','4','1'])
            assert info[1:3]==[32,0]
            z=pg.sections(p);ref=pg.sections(o)
            props=pg.examine(p,ref)[:-1]
            before=pg.examine(o,ref)[4:10]
            assert info[4:8]==[props[4],props[6],props[9],props[5]]
            print(h[:4],stage,*before,'->',*props[4:10],props[:4],flush=True)
            data.append([h,stage,sha(p),sha(o),*info[:4],*info[8:],*props,*before])
    write(gr/'native.csv','hash arm lib parent archive simd tg main_hash prefix_hash nrelocs obj same_main same_pre same_md same_reloc bytes prefix f0 f1 f3 f14 fives md orig_bytes orig_prefix orig_f0 orig_f1 orig_f3 orig_f14',data,task)
labels=['msc-base','direct-key','msc-same','direct-base','msc-key','direct-same']
submit=bind(fd.invoke,fa=gd,fr=gr)
review=bind(fd.provenance,fa=gd,fr=gr)
checked=bind(pg.checked,ledger=gr,invoke=submit,validate=review)
fields='hash case mask private rev stage name before after change gpu wins first_lo first_hi timing'
def run_one(task,h,case,mask,private,rev):
    n=12
    times,gpu,rec,tag=checked(h,case,mask,private,task,rev,n,1,'-view',labels,source)
    data=[]
    for stage in compilers:
        x,y,z=[stage+'-'+k for k in ('base','key','same')]
        assert sha(source(h,x))==sha(source(h,z))!=sha(source(h,y))
        for table in times,gpu:
            table['ref']=[(v*w)**0.5 for v,w in zip(table[x],table[z],strict=True)]
        for u,v,contrast in [(x,z,'noise'),(x,y,'base'),(z,y,'same'),('ref',y,'key')]:
            d=[100*(j/i-1) for i,j in zip(times[u],times[v],strict=True)]
            data.append([h,case,mask,private,rev,stage,contrast,fd.med(times[u]),fd.med(times[v]),
                     fd.relative(times[v],times[u]),fd.relative(gpu[v],gpu[u]),sum(t<0 for t in d),
                     min(d),max(d),sha(rec/'times.csv')])
    write(rec/'pairs.csv',fields,data,task)
    print(tag,[(r[5],r[6],r[9],r[10])for r in data if r[6] in ('noise','key')],flush=True)
    return data
def device(task,keys):
    prepare('audit')
    verify_all('audit')
    capture('audit')
    data=[]
    for h,case,mask,private in fd.panels():
        if keys and h[:4] not in keys:continue
        for rev in [0,1]:data+=run_one(task,h,case,mask,private,rev)
    assert data
    if not keys:write(gr/'pairs.csv',fields,data,task)
def summary(task):
    from statistics import median
    data=rows(gr/'pairs.csv')
    assert len(data)==160
    result=[]
    for stage in compilers:
        for name in ('noise','key','base','same'):
            for subset in ('all','one','idle','active'):
                tab=[r for r in data if r['stage']==stage and r['name']==name and (subset=='all' or
                    subset==('one' if not fd.model.layout(r['hash'])[1] else 'active' if int(r['mask']) else 'idle'))]
                def nums(k):return [float(r[k])for r in tab]
                changes=nums('change')
                pairs=[changes[i:i+2]for i in range(0,len(tab),2)]
                for i in range(0,len(tab),2):
                    a,b=tab[i:i+2]
                    assert (a['hash'],a['mask'])==(b['hash'],b['mask']) and (a['rev'],b['rev'])==('0','1')
                row=[stage,name,subset,len(changes),median(changes),median(nums('gpu')),
                     median(abs(v)for v in changes),sum(q<0 for q in changes),
                     sum(max(p)<0 for p in pairs),sum(min(p)<0<=max(p)for p in pairs),
                     min(changes),max(changes),sum(nums('wins')),median(nums('before')),median(nums('after'))]
                print(*row,flush=True)
                result.append(row)
    write(gr/'summary.csv','arm name subset orders median gpu absolute wins both flip min max win_trials before after',result,task)
if __name__=='__main__':
    task,action,*keys=sys.argv[1:]
    assert task in ('audit','run')
    if task=='run':
        for p in gd,gr:p.mkdir(exist_ok=True)
        if action in ('device','native'):held=combo.lock()
    if action=='emit':prepare(task)
    elif action in compilers:route(task,action,[stem(h,'off') for h in cohort])
    elif action=='check':verify_all(task)
    elif action=='native':capture(task)
    elif action=='device':device(task,keys)
    elif action=='summary':summary(task)
    else:raise ValueError(action)
