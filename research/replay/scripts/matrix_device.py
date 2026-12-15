"""Reuse the original PR71 study archive adapter and native-abc fixture generator in isolation."""
from matrix_build import *
from fc_control import once
import shape_bench as sb
import struct
hardware=['sg16','sg32','mp16','mp32','sgstep','mpstep']
modes=['current','fp16','six','msl',*hardware]
def fixture_host(extended=False):
    text=(replay/'bench-study.m').read_text()
    # Preserve the same root, heap, groups and pipeline descriptor.
    text=once(text,'    id<MTLFunction> f=[lib newFunctionWithName:entry];','''    if (!strncmp(names[v],"sg",2)||!strncmp(names[v],"mp",2)||!strncmp(names[v],"mx",2))
        entry=@(names[v]);
    id<MTLFunction> f=[lib newFunctionWithName:entry];''')
    # Prior midpoint stimulus is only legal at K=4. Repeat that quartet for longer K.
    for a,index in [('aa','i'),('bb','j')]:
        old=f'{a}[({index} % 4) * 4 + t]'
        text=once(text,old,old[:-1]+' % 4]')
    # Ordinary full-dot alternatives are allowed to differ. Record and verify those
    # comparisons independently, while retaining full guard, B, and split-A checks.
    text=once(text,'if ((mode == 5 || (mode >= 40 && mode < 50)))','if (v == 0 && (mode == 5 || (mode >= 40 && mode < 50)))')
    if extended:
        # Only the corrected, private host can opt into this distinct fixture ID.
        text=once(text,'    if (mode == 3) {','    if (mode == 6) {')
    return text
def host(task,tag,source):
    d=data/tag;logs=raw/tag
    if task=='run':
        for p in d,logs:p.mkdir(exist_ok=True)
    name=d/'host.m';exe=d/'host'
    assign(task,name,source)
    cmd=['xcrun','clang','-O3','-fobjc-arc','-ffp-contract=off','-framework','Foundation',
         '-framework','Metal',str(name),'-o',str(exe)]
    if task=='run'and not exe.exists():
        with (logs/'compiler.txt').open('x')as f:sp.run(cmd,check=True,stdout=f,stderr=f)
    assign(task,logs/'host.json',json.dumps(dict(cmd=cmd,src=sha(name),binary=sha(exe)),indent=2))
    return name,exe
def lib(h,k,tag):
    if k in ('fp16','six','rne'):return study/f'h{h}-{k}.metallib'
    if k in hardware or k.startswith(('sg','mp','mx')):return data/tag/'shader.metallib'
    return replay/f'h{h}-{k}.metallib'
def cases(label):
    freq,_=workload('audit')
    full=sorted(freq)
    small=[(0,50,128,128,0),(1,21,32,3,0),(2,21,32,32,0)]
    edge=small+[(0,200,128,128,0),(1,151,32,3,0),(2,151,32,32,0)]
    if label.startswith('pilot'):return small,dict(modes=(0,1))
    if label.startswith('all'):return full,dict(modes=(0,1))
    if label.startswith('stress'):return edge,dict(modes=(6,5,13,27,35,43),chains=(1,3))
    if label.startswith('split'):return full,dict(modes=(0,),split=True)
    if label.startswith('timing'):return full,dict(modes=(0,),trials=len(modes),reps=16)
    raise ValueError(label)
def setup(task,tag,label,host_tag='fixture',keys=modes):
    d=data/label;out=raw/label
    if task=='run':d.mkdir(exist_ok=True)
    special=label.startswith('stress')
    f,e=host('audit','midpoint' if special else host_tag,fixture_host(special))
    if task=='run'and not (d/'bench-study').exists():shutil.copy2(e,d/'bench-study')
    assign(task,d/'bench-study.m',f.read_bytes())
    assert sha(d/'bench-study')==sha(e)
    inputs,kw=cases(label)
    for h in sorted(set(x[0]for x in inputs)):
        for k in keys:
            assign(task,d/f'h{h}-{k}.metallib',lib(h,k,tag).read_bytes())
    if task=='run'and not(out/'archive-hashes.json').exists():
        assert not out.exists()
        held=view_combo.lock()
        sb.work=d;sb.raw=raw
        sb.run(label,keys,inputs,**kw)
    meta=json.loads((out/'manifest.json').read_text())
    assert meta['executable']==sha(e) and meta['source']==sha(f) and meta['variants']==keys
    assert meta['modes']==list(kw['modes']) and meta['chains']==list(kw.get('chains',(1,)))
    assert meta['split']==kw.get('split',False)
    assert (out/'load.log').read_text().startswith('Apple M5 Pro')
    archives=json.loads((out/'archive-hashes.json').read_text())
    for libfile,v in meta['libs'].items():
        p=d/libfile
        assert sha(p)==v and sha(d/(libfile+'.archive.bin'))==archives[libfile]
    return d,out
def error_metrics(actual,reference):
    # Count raw mismatches first. Restrict absolute/ULP statistics to finite pairs.
    def rank(x):return 32768-(x&32767)if x&32768 else x+32768
    changed=nonfinite=zero=ulp=0;worst=0.;first=None
    for i,(a,b)in enumerate(zip(memoryview(actual).cast('H'),memoryview(reference).cast('H'),strict=True)):
        if a==b:continue
        if first is None:first=(i,f'{a:04x}',f'{b:04x}')
        changed+=1
        if max(a&32767,b&32767)>=31744:nonfinite+=1;continue
        if not ((a|b)&32767):zero+=1
        ulp=max(ulp,abs(rank(a)-rank(b)))
        x,y=struct.unpack('<ee',struct.pack('<HH',a,b))
        worst=max(worst,abs(x-y))
    return [changed,nonfinite,zero,ulp,worst,*(first or ('','',''))]
def check(task,tag,label,keys=modes):
    d,out=setup(task,tag,label,keys=keys)
    plan=[r.split()for r in (out/'plan.txt').read_text().splitlines() if r.split()[-2]!='-2']
    entries=rows(out/'measure.csv')
    totals=defaultdict(Counter)
    comparisons=[];binaries=[]
    with (out/'outputs.bin').open('rb')as f:
        for row,run in zip(entries,plan,strict=True):
            v=int(run[0]);label0=run[1];h,m,k,n,z,mode,trial,reps=map(int,run[2:])
            assert label0==row['kernel']==keys[v] and row['guard']=='0'
            assert [int(row[x])for x in 'shader m k n slice mode trial reps'.split()]==list(map(int,run[2:]))
            if trial>=0:continue
            actual=f.read(2*m*n);expected=f.read(2*m*n)
            assert len(actual)==len(expected)==2*m*n
            if v==0:before=actual;ref=expected;key=run[2:]
            if label0=='fp16':fp=actual
            assert key==run[2:] and ref==expected
            details=error_metrics(actual,before)
            assert details[0]==int(row['vs_capture']) and error_metrics(actual,expected)[0]==int(row['diff'])
            if v>1:assert len(fp)==len(before)
            dif=error_metrics(actual,fp)[0] if v>1 else 0
            comparisons.append([h,m,k,n,z,mode,reps,label0,m*n,*details,dif,hashlib.sha256(actual).hexdigest()])
            totals[h,mode,label0].update(words=m*n,changed=details[0],vs_fp16=dif,nonfinite=details[1],signed_zero=details[2],arrays=1)
        assert not f.read(1)
    save(out/'differences.csv','h m k n slice mode reps variant words changed nonfinite zeros max_ulp max_abs first got want vs_fp16 digest',comparisons,task)
    results=[]
    for (h,mode,v),cnt in sorted(totals.items()):
        results.append([h,mode,v,*cnt.values()])
    save(out/'results.csv','h mode variant words changed vs_fp16 nonfinite zeros arrays',results,task)
    for v in keys:
        sub=[r for r in comparisons if r[7]==v]
        print(v,len(sub),'arrays',sum(r[9]for r in sub),'of',sum(r[8]for r in sub),'different vs stock')
    for k,file in sorted((p.name,p)for p in d.glob('*.metallib')):
        image=d/(k+'.archive.bin')
        binaries.append([k,sha(file),image.stat().st_size,sha(image),sha(d/(k+'.archive'))])
    save(out/'native.csv','name lib bytes main archive',binaries,task)
    save(out/'checksums.csv','file sha',[[q.name,sha(q)]for q in sorted(out.iterdir())if q.name not in ('checksums.csv','rates.csv','weights.csv')],task)
if __name__=='__main__':
    task,tag,label=sys.argv[1:];locations(task)
    if tag=='build':host(task,label,fixture_host(label=='midpoint'))
    else:check(task,tag,label)
