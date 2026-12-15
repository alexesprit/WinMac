"""Same store values and texture shape as the complete stock shader.
Every scheduling variant uses exactly the same MSL pipeline within a series.
"""
from store_records import *
from column_command import validate
def build_host():
    header=(root/'rt/src/whole_device.mm').read_text().split('int main(')[0]
    src=header+(root/'rt/src/store_host.inc').read_text()
    (buf/'driver.mm').write_text(src)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-I',root/'rt/src','-framework','Foundation','-framework','Metal',buf/'driver.mm','-o',buf/'driver'],check=True)
def metal():
    sp.run(['metal','-fmodules-cache-path='+str(buf/'modules'),'-std=metal3.1','-O3','-c',root/'rt/src/store.metal','-o',buf/'store.air'],check=True)
    sp.run(['metallib',buf/'store.air','-o',buf/'store.metallib'],check=True)
def records(m,tag):
    src=(buf/f'records-{m}.bin').read_bytes()
    order=tag.split('-')[1]
    if order=='row':return src
    if order=='dense':
        bits=[src[i:i+48] for i in range(0,len(src),48) if src[i+12]]
        assert len(bits)==3570
        bits.sort(key=lambda b:struct.unpack_from('2I',b)[::-1])
        return b''.join(bits).ljust(len(src),b'\0')
    assert order in ('col','random','morton','block')
    seq=struct.unpack('<1024I',(out/'order0-776d-0'/('msc-'+order+'.list')).read_bytes())
    assert sorted(seq)==[x+256*y for y in range(32) for x in range(32)]
    stride=32*48
    return b''.join(src[i*stride:(i+1)*stride] for j in seq for i in [(j&255)+32*(j>>8)])
def run(tag,m,priv,depth,reps,args):
    d=buf/tag;p=evidence/tag
    d.mkdir();p.mkdir()
    for name in args:(d/(name+'.bin')).write_bytes(records(m,name))
    lib=d/'test.metallib';shutil.copy2(buf/'store.metallib',lib)
    cmd=[buf/'driver',d,a/(g+'.slots'),m,reps,priv,depth,lib,*args]
    meta={'mode':m,'private':priv,'depth':depth,'reps':reps,'order':args,'argv':list(map(str,cmd)),
          'driver':sha(buf/'driver'),'library':sha(lib)}
    (p/'meta.json').write_text(json.dumps(meta,indent=2))
    with (p/'times.csv').open('w') as f,(p/'run.log').open('w') as e:
        sp.run(meta['argv'],check=True,stdout=f,stderr=e,timeout=120)
    with (p/'extract.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',Path(str(lib)+'.archive')],stdout=f,check=True)
def verify(v,x,k,depth,axis):
    stride=86*43*16
    assert len(x)==stride*72 and len(v)==stride*depth
    empty=struct.pack('<4f',*(.25+(k%7+c)/32 for c in range(4)))
    ref=x+empty*(86*43*(depth-72))
    if not axis:assert ref==v
    else:
        assert depth==86 and ref!=v
        for y in range(43):
            for z in range(86):
                i=16*86*(z*43+y);base=(y*86+z)*16
                for b in range(16):assert ref[i+b:i+b+86*16:16]==v[base+b::stride]
def score(tag,mode):
    d=buf/tag;p=evidence/tag
    meta=json.loads((p/'meta.json').read_text())
    m=meta['mode'];args=meta['order'];n=len(args);depth=meta['depth']
    assert meta['library']==sha(d/'test.metallib')==sha(buf/'store.metallib')
    assert meta['driver']==sha(buf/'driver')
    clocks=read(p/'times.csv')
    validate(clocks,str(meta['private']),(p/'run.log').read_text())
    assert len(clocks)==n*(1+meta['reps'])
    ts={k:[] for k in args}
    for t,x in enumerate(clocks):
        i=(t//n+t%n)%n
        assert int(x['trial'])==t//n and int(x['index'])==i
        if t>=n:ts[args[i]].append(float(x['us']))
    rows=[];main=sha(d/'test.metallib.archive.bin')
    ref=data(m)
    for i,k in enumerate(args):
        assert records(m,k)==(d/(k+'.bin')).read_bytes()
        for j,z in enumerate(ref):
            verify((d/f'gpu-{i}-{284-j}.bin').read_bytes(),z,284-j,depth,k.endswith('-axis'))
        med=statistics.median
        rows.append([tag,m,meta['private'],depth,k,len(ts[k]),round(med(ts[k]),4),round(med(100*(u/r-1) for u,r in zip(ts[k],ts['lane-row'])),3),main])
    writefile=p/'scores.csv'
    outrows=[('tag mode private depth schedule trials us paired_pct main').split()]+[list(map(str,row)) for row in rows]
    if mode=='audit':assert list(csv.reader(writefile.open()))==outrows
    else:
        with writefile.open('w') as fp:csv.writer(fp).writerows(outrows)
    print(tag,main[:12],[(r[4],r[6]) for r in rows],flush=True)
    return rows
if __name__=='__main__':
    if sys.argv[1]=='run':
        _,_,tag,m,p,d,n,*args=sys.argv
        run(tag,int(m),int(p),int(d),int(n),args)
        score(tag,'run')
    elif sys.argv[1]=='audit':
        for tag in sys.argv[2:]:score(tag,'audit')
    else:
        for arg in sys.argv[1:]:{'host':build_host,'metal':metal}[arg]()
