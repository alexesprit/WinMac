"""Ten-arm rotated timing. No compilation, lookup or output reads inside measured encoders."""
import fc_launch as run4
from fc_launch import *
from statistics import median
from math import sqrt
work=out4/'timing';raw=log4/'timing'
order=['msc-base','direct-empty','msc-early','direct-same','msc-late',
       'direct-base','msc-empty','direct-early','msc-same','direct-late']
def driver():
    x=run4.driver(0)
    x=once(x,'    std::vector<std::array<int32_t,6>> keys;',r'''    auto needsKey=[](const char *file)->bool{
        NSString *s=@(file);
        return [s hasSuffix:@"-early.metallib"]||[s hasSuffix:@"-late.metallib"];
    };
    std::vector<std::array<int32_t,6>> keys;''')
    x=once(x,'if((arg-6)%5){','if(needsKey(argv[arg])){')
    x=once(x,'    id<MTLLibrary> lib=nil;\n    id<MTL4Archive> pack=nil;\n    bool ready[10]={};\n','')
    u=x.index('        uint64_t a=tick();')
    v=x.index('        check(ps && ps.threadExecutionWidth',u)
    x=x[:u]+(src/'fc_time.inc').read_text()+x[v:]
    x=once(x,'assert(count==10 && repeat==1);','assert(count==10 && repeat==8);')
    u=x.index('        U fallback=(i/5)*5')
    v=x.index('        [e setBytes:s',u)
    return x[:u]+(src/'fc_time_guard.inc').read_text()+x[v:]
def build(task):
    if task=='run':
        for p in work,raw:p.mkdir(exist_ok=True)
    p=work/'run.mm';assign(task,p,driver())
    records=[]
    for code in [0,1]:
        exe=work/f'run{code}'
        if task=='run' and not exe.exists():
            sp.run(['xcrun','clang++','-std=c++17','-mmacosx-version-min=26.0','-fobjc-arc','-O2',f'-DSTUDY_PRIVATE={code}',
                    '-I',root/'replay/src','-I',src,'-I',mx.mix,p,mx.mix/'libkeys.a',
                    '-framework','Metal','-framework','Foundation','-framework','Security','-liconv','-o',exe],check=True)
        records.append([code,*[sha(s)for s in (p,exe,mx.mix/'libkeys.a',src/'fc_four.h')]])
    save(raw/'build.csv','private host exe checker desc',records,task)
def files(h,k,b):
    compiler,role=k.split('-')
    if role in ('early','base','same'):
        p=mx.member(h,compiler,b if role=='early'else -1)
        return p,Path(str(p)+'.archive')
    assert role in ('empty','late')
    p=filename(h,compiler,0)
    return p,file4(p)
def execute(task,h,b,rev):
    kinds=order[::-1] if rev else order
    priv=mx.fd.family.index(h)%2
    tag=f'grid-{h[:4]}-{mx.line(b)}-{rev}'
    archives={f'FC_PATH_{i}':str(files(h,k,b)[1])for i,k in enumerate(kinds)}
    def prepare(dest,names):
        assert kinds==names
        for k in names:
            if k.split('-')[-1] in ('early','late'):
                (dest/(k+'.metallib.gate')).write_bytes(md.gate(h,b))
    submit=md.bind(mx.fd.invoke,fa=work,fr=raw,prepare=prepare)
    checked=md.bind(mx.fd.provenance,fa=work,fr=raw)
    layout=mx.fm/(h+'.slots')
    exe=work/f'run{priv}'
    _,env=mx.valid(h)
    opts=dict(env,MIX_BITS=str(b),**archives)
    if task=='run' and not (raw/tag).exists():
        submit(tag,h,'short',kinds,exe,layout,1024,8,10,priv,stagefn=lambda h,k:files(h,k,b)[0],env_add=opts)
    folder,rec,meta,wall,times,post=checked(tag)
    assert not any(any(v)for v in post.values())
    assert meta['kinds']==kinds and meta['hash']==h and meta['trials']==10 and meta['sets']==8 and meta['groups']==1024
    assert meta['private']==priv and meta['layout']==sha(layout) and meta['exe']==sha(exe)
    orig=pg.identity(h,'short',1,priv)
    inputs=json.loads((mx.fd.fr/orig/'meta.json').read_text())
    assert inputs['env']['STUDY_SETS']=='1'
    assert meta['env']==dict(inputs['env'],STUDY_SETS='8',**opts)
    stamps=re.findall(r'^timed (\d+) (\d+) (\d+) (\d+) (\d+)$',(rec/'run.log').read_text(),re.M)
    assert len(stamps)==110
    for row,pick in zip(rows(rec/'times.csv'),stamps,strict=True):
        j,i,active,x,y=map(int,pick)
        assert j==int(row['trial'])and i==int(row['index'])
        assert active==int(kinds[i].endswith(('-early','-late'))) and x==b&1 and y==b>>1
    refs=rows(grid.log/f'{h}-plain-verify.csv')
    checks=[]
    for i,k in enumerate(kinds):
        lib=folder/(k+'.metallib')
        p,q=files(h,k,b)
        assert sha(lib)==sha(p)
        if k.endswith(('-early','-late')):assert (folder/(k+'.metallib.gate')).read_bytes()==md.gate(h,b)
        assert k.split('-')[0] in mx.compilers
        images=[(folder/f'gpu-{i}-{j}.sha256').read_bytes().hex()for j in range(281,291)]
        assert all(images==[r[f's{j}']for j in range(281,291)] for r in refs)
        checks.append([k,sha(lib),sha(q),*images])
    save(rec/'checked.csv','name lib archive '+' '.join(f's{j}'for j in range(281,291)),checks,task)
    result=[]
    for stage in mx.compilers:
        a,s,c,z,e=[stage+'-'+v for v in ('base','same','early','late','empty')]
        assert files(h,a,b)==files(h,s,b) and files(h,e,b)==files(h,z,b)
        for values in times,wall:values['mid']=[sqrt(x*y)for x,y in zip(values[a],values[s],strict=True)]
        for x,y,title in [(a,s,'duplicate'),('mid',c,'early'),('mid',z,'late'),('mid',e,'empty'),(e,z,'inside'),(c,z,'placement')]:
            win=sum(i>j for i,j in zip(times[x],times[y],strict=True))
            result.append([h,b,rev,stage,title,mx.fd.med(times[x]),mx.fd.med(times[y]),mx.fd.relative(times[y],times[x]),
                           mx.fd.relative(wall[y],wall[x]),win,sha(rec/'times.csv')])
    print(tag,' '.join(row[3]+'-'+row[4]+'='+str(row[7])for row in result[:4]+result[6:10]),flush=True)
    save(rec/'pairs.csv',fields,result,task)
    return result
fields='hash live reverse stage arm before after encoder command wins raw'
def panel(task,ids,probe=False):
    build('audit')
    data=[]
    for h in mx.subset(ids):
        modelref=f'rt/artifacts/family/model/wide-{h[:4]}-short-1-1024'
        with derived.window([modelref]) if derived.PATH.exists() else nullcontext():
            for rev in [0,1]:
                for b in (range(3,-1,-1)if rev else range(4)):
                    data+=execute(task,h,b,rev)
                    if probe:return
    assert len(data)==192
    save(raw/'pairs.csv',fields,data,task)
if __name__=='__main__':
    task,phase,*ids=sys.argv[1:]
    assert task in ('run','audit')and phase in ('build','probe','panel')
    if phase=='build':build(task)
    else:
        if task=='run':held=mx.combo.lock()
        panel(task,ids,phase=='probe')
