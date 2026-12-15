"""Exercise changed rooted libraries with the same local converter and strict archive path.
These modules have no known bindings. Never dispatch them.
"""
from lds_census import *
table=r/'lds-final.csv'
def cases():
    for x in csv.DictReader(out.open()):
        if x['different']=='1':
            for k in ['off','on']:yield x['hash'],k
def prepare():
    cmd=panel/'convert.py'
    s=(work/'convert.py').read_text()
    original="folder=base/'replay/artifacts/shapes'"
    assert s.count(original)==1
    cmd.write_text(s.replace(original,"folder=base/'msc/artifacts/lds-panel'"))
    todo=[h+'-'+k for h,k in cases() if not (panel/f'{h}-{k}-typed.original.ll').is_file()]
    for i in range(0,len(todo),24):
        print('convert',i,len(todo),flush=True)
        sp.run([sys.executable,cmd,*todo[i:i+24]],check=True)
def archive():
    have={(x['hash'],x['state']) for x in csv.DictReader(table.open())} if table.is_file() else set()
    with table.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash state group width words tg bytes sha dx_ult dx_select dx_branch air_ult air_barriers'.split())
        for h,state in cases():
            if (h,state) in have:continue
            name=f'{h}-{state}'
            dx=(panel/(name+'.dxil.dis')).read_text()
            ir=(panel/(name+'-typed.original.ll')).read_text()
            words=int(re.search(r'^@lds = .*?addrspace\(3\) global \[(\d+) x i32\]',dx,re.M)[1])
            dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
            lib=panel/(name+'.metallib')
            width,tg=sp.check_output([a/'archive-panel',*dims,lib],text=True).strip().split(',')
            arch=str(lib)+'.archive'
            sp.run([root/'agx/scripts/extract',arch],check=True,stdout=sp.DEVNULL)
            main=Path(arch+'.bin')
            def checks(text,limits):
                return sum(int(n) in limits for n in re.findall(r'icmp ult i32 [^,]+, (\d+)$',text,re.M))
            w.writerow([h,state,'x'.join(dims),width,words,tg,main.stat().st_size,sha(main),
                checks(dx,[words]),dx.count('select i1 true'),dx.count('br i1 '),checks(ir,[words,words*4]),ir.count('call void @air.wg.barrier')])
            have.add((h,state))
            if len(have)%20==0:print('archive',len(have),flush=True)
def review():
    census={x['hash']:x for x in csv.DictReader(out.open())}
    stats=list(csv.DictReader(table.open()))
    assert list(cases())==[(x['hash'],x['state']) for x in stats]
    diff=[]
    for l,z in zip(stats[::2],stats[1::2]):
        for k in ['hash','group','width','words']:assert l[k]==z[k],l
        def delta(k):return int(l[k])-int(z[k])
        diff.append([l['hash'],l['group'],int(l['sha']==z['sha']),int(census[l['hash']]['proved']),
            *[delta(k) for k in ['dx_ult','dx_branch','air_ult','air_barriers','tg','bytes']]])
    with (r/'lds-impact.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash group equal last proved branches air barriers tg bytes'.split());w.writerows(diff)
    print('pairs',len(diff),'identical',sum(x[2] for x in diff),'last != final',sum(x[3]!=x[4] for x in diff))
    for k,name in enumerate(['dx_ult','branches','air_ult','barriers','tg','bytes'],4):
        vals=[x[k] for x in diff]
        print(name,'sum',sum(vals),'smaller',sum(v>0 for v in vals),'larger',sum(v<0 for v in vals),'min',min(vals),'max',max(vals))
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k in ['prepare','archive','review']:globals()[k]()
        else:raise ValueError(k)
