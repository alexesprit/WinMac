"""Run a two-encoder candidate. Verify the intermediate, both volumes, and
all eight other images against the original shader's saved XYZ results.
"""
from defer_volume import *
from column_command import validate
import os
def lookup(h,build):
    route,_,kind=build.partition('-')
    if kind in ('','clear'):return lib(h,route)
    create(h,route,kind,'audit')
    return path(h,route,kind)
def run(tag,h,m,priv,order,trials,kinds):
    assert h in (g,other) and m in range(6) and order in ('row','morton','col','random','block')
    assert 'msc' in kinds and len(kinds)==len(set(kinds))
    prev(h,m)
    d=tmp/tag;r=result/tag;d.mkdir();r.mkdir()
    files=[]
    for k in kinds:
        dest=d/(k+'.metallib');shutil.copy2(lookup(h,k),dest);files.append(dest)
    shutil.copy2(buf/'store.metallib',d/'post.metallib')
    layout=a/(h+'.slots');exe=tmp/f'driver{priv}'
    cmd=list(map(str,[exe,d,layout,m,1024,trials,*files]))
    key='msc'+('' if order=='row' else '-'+order)
    meta=dict(tag=tag,hash=h,mode=m,private=priv,order=order,trials=trials,kinds=kinds,argv=cmd,
              exe=sha(exe),layout=sha(layout),env=key)
    (r/'meta.json').write_text(json.dumps(meta,indent=2))
    with (r/'times.csv').open('w') as f,(r/'run.log').open('w') as e:
        v=sp.run(cmd,stdout=f,stderr=e,env=dict(os.environ,STUDY_LIST=key),timeout=150)
    if v.returncode:print((r/'run.log').read_text()[-620:]);v.check_returncode()
    with (r/'archive.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*sorted(d.glob('*.archive'))],stdout=f,check=True)
def predict(folder,i):
    a,b=[(folder/f'gpu-{i}-{slot}.bin').read_bytes() for slot in (284,283)]
    base=86*43
    assert len(a)==len(b)==base*16*72
    rows={}
    for y in range(42):
        for x in range(85):
            p=y*86+x;start=p*16
            rgb=[v[start:start+12]+bytes(4) for v in (a,b)]
            assert a[start:start+16]==rgb[0] and b[start:start+16]==rgb[1][:12]+struct.pack('f',1)
            rows[p]=struct.pack('<4I',x,y,0,1)+b''.join(rgb)
    assert len(rows)==3570
    return rows
def compare(tag,mode):
    d=tmp/tag;r=result/tag;meta=json.loads((r/'meta.json').read_text())
    h=meta['hash'];m=meta['mode'];priv=meta['private'];order=meta['order'];kinds=meta['kinds']
    assert meta['exe']==sha(tmp/f'driver{priv}') and meta['layout']==sha(a/(h+'.slots'))
    assert sha(d/'post.metallib')==sha(buf/'store.metallib')
    assert sha(d/'post.metallib.archive.bin')==sha(buf/'pilot/test.metallib.archive.bin')
    listname=meta['env']+'.list'
    assert (d/listname).read_bytes()==(out/'order0-776d-0'/listname).read_bytes()
    prevdir,j=prev(h,m)
    expected=predict(prevdir,j)
    clock=read(r/'times.csv');msg=(r/'run.log').read_text();ts={k:[] for k in kinds}
    n=len(kinds)
    assert len(clock)==(meta['trials']+1)*n and msg.count('width=32 shared=0')==n
    validate(clock,str(priv),msg)
    for i,v in enumerate(clock):
        z=(i//n+i%n)%n
        assert i//n==int(v['trial']) and z==int(v['index'])
        if i>=n:ts[kinds[z]].append(float(v['us']))
    med=statistics.median;rows=[];images=[]
    for i,k in enumerate(kinds):
        route,_,which=k.partition('-')
        p=d/(k+'.metallib');main=Path(str(p)+'.archive.bin')
        assert sha(p)==sha(lookup(h,k))
        if which in ('clear',''):assert sha(main)==sha(Path(str(lib(h,route))+'.archive.bin'))
        sent=0
        if which:
            pred=bytearray(116*32*48)
            for index,rec in expected.items():
                x=index%86
                if which=='emit' or (which=='half' and x%2==0) or (which=='first' and x==0):
                    pred[index*48:index*48+48]=rec;sent+=1
            got=(d/(k+'.records')).read_bytes()
            assert got==pred,(tag,k,'record bytes',sum(x!=y for x,y in zip(got,pred)))
        for slot in range(281,291):
            v=d/f'gpu-{i}-{slot}.bin';w=prevdir/f'gpu-{j}-{slot}.bin'
            assert sha(v)==sha(w),(tag,k,slot)
            images.append([k,slot,v.stat().st_size,sha(v)])
        pc=med(100*(x/y-1) for x,y in zip(ts[k],ts['msc']))
        rows.append([tag,h,m,priv,order,k,sent,len(ts[k]),round(med(ts[k]),4),round(pc,3),main.stat().st_size,sha(main)])
    for f,head,v in [('scores','tag hash mode private order build sent samples us paired_pct main_size main',rows),('images','build slot bytes sha',images)]:
        p=r/(f+'.csv');new=[head.split()]+[list(map(str,x)) for x in v]
        if mode=='audit':assert list(csv.reader(p.open()))==new
        else:
            with p.open('w') as fp:csv.writer(fp).writerows(new)
    print(tag,[(x[5],x[6],x[8],x[9]) for x in rows],flush=True)
    return rows
if __name__=='__main__':
    if sys.argv[1]=='run':
        _,_,tag,h,m,priv,order,trials,*kinds=sys.argv
        run(tag,{q[:4]:q for q in (g,other)}[h],int(m),int(priv),order,int(trials),kinds)
        compare(tag,'run')
    else:
        for tag in sys.argv[2:]:compare(tag,sys.argv[1])
