"""Reuse the whole Gather host, strict archives, interval audit and original full surfaces."""
from column import *
from whole_audit import intervals,read
import json,statistics,shutil
def locate(h,kind):
    if kind.endswith(('-col','-morton','-block','-random')):kind=kind.split('-')[0]
    if kind.endswith(('-switch-axis','-squad-axis')):kind=kind[:-5]
    if kind in ('msc','direct'):return lib(h,kind)
    return name(h,*kind.split('-',1))
def prev(h,m):
    d=r/(f'serial-{h[:4]}-{m}-0' if m<2 else f'active-{h[:4]}-{m}')
    info=json.loads((d/'meta.json').read_text())
    assert info['hash']==h and info['mode']==m and info['libraries']['msc']==sha(lib(h,'msc'))
    assert 'bad=0 nonuniform=0' in (r/(d.name+'.txt')).read_text()
    return d,info['order'].index('msc')
def execute(h,tag,m,reps,kinds):
    prev(h,m)
    p=log/tag;d=out/tag
    assert 'msc' in kinds and 2<=len(kinds)<=5 and (reps+1)*len(kinds)<=48 and len(set(kinds))==len(kinds)
    d.mkdir();p.mkdir()
    paths=[];hashes={}
    for k in kinds:
        base=locate(h,k)
        f=d/(k+'.metallib')
        shutil.copyfile(base,f);paths.append(str(f));hashes[k]=sha(f)
    assert all(not k.endswith('-axis') or tag.startswith('axis-') for k in kinds)
    exe=out/'axis' if tag.startswith('axis-') else a/'serial';layout=a/(h+'.slots')
    if tag.startswith('axis-iso'):
        assert tag[5:9] in ('iso0','iso1')
        exe=out/tag[5:9]
    if tag.startswith('axis-iso1-toggle'):
        exe=out/'toggle1'
    else:assert not any('switch' in k or 'squad' in k for k in kinds)
    if tag.startswith('order'):
        assert tag[5] in '01'
        exe=out/tag[:6]
    args=[str(exe),str(d),str(layout),str(m),'1024',str(reps),*paths]
    meta=dict(hash=h,mode=m,reps=reps,order=kinds,sha=hashes,cmd=args,host=sha(exe),layout=sha(layout))
    (p/'meta.json').write_text(json.dumps(meta,indent=2))
    with (p/'times.csv').open('w') as f,(p/'run.log').open('w') as e:
        cmd=sp.run(args,timeout=120,stdout=f,stderr=e)
    if cmd.returncode:
        print((p/'run.log').read_text()[-750:]);cmd.check_returncode()
    with (p/'archive.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*sorted(d.glob('*.archive'))],stdout=f,check=True)
def audit(tag,mode):
    p=log/tag;d=out/tag;meta=json.loads((p/'meta.json').read_text())
    h=meta['hash'];m=meta['mode'];kinds=meta['order'];n=len(kinds)
    assert sha(Path(meta['cmd'][0]))==meta['host'] and sha(Path(meta['cmd'][2]))==meta['layout']
    orig,j=prev(h,m)
    samples=read(p/'times.csv')
    assert len(samples)==n*(meta['reps']+1)
    ts={k:[] for k in kinds}
    for t,v in enumerate(samples):
        i=(t//n+t%n)%n
        assert int(v['trial'])==t//n and int(v['index'])==i and float(v['us'])>0
        if t>=n:ts[kinds[i]].append(float(v['us']))
    note=(p/'run.log').read_text()
    assert note.count('width=32 shared=0')==n and 'copies 8' in note
    if tag.startswith(('axis-iso','order')):
        from column_command import validate
        clock=tag[:6] if tag.startswith('order') else tag[5:9]
        ok=validate(samples,clock,note)
    else:
        clock=intervals(p)
        ok=not any(clock[:2]) and clock[2]<=clock[3]*1.01
    print(tag,clock,ok)
    rows=[];alltex=[];ref=ts['msc'];mid=statistics.median
    for i,k in enumerate(kinds):
        path=d/(k+'.metallib')
        assert sha(path)==meta['sha'][k]==sha(locate(h,k))
        main=Path(str(path)+'.archive.bin')
        target=Path(str(lib(h,k.split('-')[0]))+'.archive.bin')
        same=sha(main)==sha(target)
        if k in ('msc','direct'):assert same
        eq=0
        for slot in range(281,291):
            v=d/f'gpu-{i}-{slot}.bin';w=orig/f'gpu-{j}-{slot}.bin'
            assert v.stat().st_size==w.stat().st_size
            b=sha(v)==sha(w);eq+=b
            alltex.append([k,slot,v.stat().st_size,sha(v),sha(w),int(b)])
        median=round(mid(ts[k]),4)
        pct=round(100*mid(x/y-1 for x,y in zip(ts[k],ref)),3)
        rows.append([tag,h,m,k,len(ref),int(ok),eq,median,pct,main.stat().st_size,int(same),sha(main)])
        print(' ',k,eq,median,pct,main.stat().st_size,int(same),flush=True)
    write(tag+'/scores.csv','tag hash mode build trials clock equal us paired_pct size same_route main',rows,mode)
    write(tag+'/images.csv','build slot bytes gpu ref equal',alltex,mode)
    assert all(q[6]==10 for q in rows)
    return rows
if __name__=='__main__':
    if sys.argv[1]=='run':
        _,_,tag,h,m,reps,*k=sys.argv
        execute({x[:4]:x for x in (g,other)}[h],tag,int(m),int(reps),k)
        audit(tag,'run')
    else:
        for t in sys.argv[2:]:audit(t,sys.argv[1])
