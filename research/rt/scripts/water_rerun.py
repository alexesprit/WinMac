"""Require identical compiler products after strengthening the private retry proof."""
from water_series import *
def emit_safe():
    saved=b/'safe';logs=l/'safe'
    saved.mkdir(exist_ok=True);logs.mkdir(exist_ok=True)
    with (l/'recurrence.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash mode hit reference dxil same ssa root layout'.split())
        for h,m in cases():
            name=h+'-'+m
            path=saved/(name+'.dxil');log=logs/(name+'.log')
            if not path.exists():
                env=environment('local' if 'local' in m else 'off',path,True)
                env.pop('STUDY_TRACE',None);env.pop('STUDY_DIM_TRACE',None)
                with log.open('w') as output:
                    sp.run([binary,data/(h+'.cdxil'),rows[h]['mode']],cwd=tree,stdout=output,stderr=output,
                           env=dict(env,STUDY_DIM_MODE=m),timeout=90,check=True)
            same=[sha(path.with_suffix(ext))==sha((b/path.name).with_suffix(ext)) for ext in ('.dxil','.ssa','.root','.layout')]
            hits=log.read_text().count('width proof ')
            if not all(same):print(name,hits,same,log.read_text()[:112],flush=True)
            w.writerow([h,m,hits,sha(b/path.name),sha(path),*same])
def check():
    records=list(csv.DictReader((l/'recurrence.csv').open()))
    print(len(records),Counter((r['mode'],r['hit'],r['same']) for r in records))
    assert [(r['hash'],r['mode']) for r in records]==list(cases())
    for z in records:
        p=b/(z['hash']+'-'+z['mode']+'.dxil')
        assert sha(p)==z['reference'] and sha(b/'safe'/p.name)==z['dxil']
        assert all(z[k]=='True' for k in ['same','ssa','root','layout'])
        assert all(sha(p.with_suffix(ext))==sha((b/'safe'/p.name).with_suffix(ext)) for ext in ('.ssa','.root','.layout'))
def rem(x,values,wrong=False):
    live=x
    groups=[]
    for _ in range(34):
        if not live:break
        chosen=values[(live&-live).bit_length()-1]
        served=sum(1<<i for i,v in enumerate(values) if v==chosen and live>>i&1)
        groups.append(served)
        live=(x if wrong else live)&~served
    return groups,live
def counter():
    for n in [1,2,4,8,16,32]:
        keys=[j%n for j in range(32)]
        right,x=rem(0xffffffff,keys)
        wrong,y=rem(0xffffffff,keys,True)
        assert not x and len(right)==n
        assert bool(y)==(n>1) and (n==1 or all(v==wrong[i%2] for i,v in enumerate(wrong)))
        print(n,'rounds',len(right),'reset after 34',hex(y),'groups',[hex(z) for z in wrong[:4]])
if __name__=='__main__':
    if sys.argv[1]=='run':emit_safe()
    if sys.argv[1]=='counter':counter()
    else:check()
