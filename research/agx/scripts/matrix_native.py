"""Match complete archived bodies, not mnemonic guesses or read-through percentages."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'replay/scripts'))
from matrix_inputs import *
from regions import regions
agx=root/'agx'
native=agx/'artifacts/matrix'
record=agx/'raw/matrix'
tool=agx/'artifacts/study/controlled/metal-archive-extractor'
db=agx/'artifacts/tools/m5-agx-decoder/isadb.py'
otool=Path(sp.check_output(['xcrun','-f','otool'],text=True).strip())
def dirs(task,tag):
    d=native/tag;l=record/tag
    if task=='run':
        for p in (d,l):p.mkdir(parents=True,exist_ok=True)
    return d,l
def extract(task,archive,base):
    obj=Path(str(base)+'.obj');code=Path(str(base)+'.bin')
    for mode,out,p in [('compute',obj,archive),('main-shader',code,obj)]:
        if task=='run'and not out.exists():
            sp.run([tool,'--extract-'+mode,out,p],check=True,capture_output=True)
        assert out.stat().st_size>0
    p=code.read_bytes()
    assert len(p)%2==0 and p in obj.read_bytes() and p in archive.read_bytes()
    reloc=sp.check_output([otool,'-r',obj],text=True)
    return p,obj,len(reloc.splitlines())-1
def census(code):
    bins=[]
    for shift in (0,1):
        x=range(shift,len(code)-13,2)
        y=range(shift,len(code)-11,2)
        bins.extend([sum(code[i]==47 and code[i+2]==5 and code[i+5]==32 for i in x),
                     sum(code[i]==207 and code[i+2]in(84,86)for i in y)])
    return bins+[sum(name=='tg-barrier'for _,_,name in regions(code))]
labels=['all','allReuse','allControl','vec3','vone1','vgpilot','vsBatch128','signStress']
def inventory(task,tag):
    d,l=dirs(task,tag)
    table=[];bytext=defaultdict(list);binaries={}
    for label in labels:
        paths=sorted((data/label).glob('h?-*.metallib.archive'))
        assert paths
        for file in paths:
            k=file.name.split('.')[0];h,kind=k.split('-',1)
            base=file if Path(str(file)+'.bin').exists() else d/(label+'-'+k)
            code,obj,count=extract(task,file,base)
            table.append([label,h,kind,len(code),*census(code),count,
                         hashlib.sha256(code).hexdigest(),sha(obj),sha(file),str(Path(str(base)+'.bin').relative_to(root))])
            bytext[code].append((label,h,kind))
            binaries[label,h,kind]=code
    save(l/'bodies.csv','run h name bytes sg_even cf_even sg_odd cf_odd wg rel_lines text obj archive path',table,task)
    cmp=[]
    for a,b,c,e in [('all','mp16','all','mp32'),('all','sg16','all','sg32'),('all','sgstep','allReuse','sgstep'),
             ('all','mpstep','allReuse','mpstep'),('vsBatch128','fp16','vsBatch128','duplicate'),
             ('all','fp16','allControl','fp16'),('vec3','current','vec3','capture'),
             ('vsBatch128','mxsource','vgpilot','mxwave'),('vone1','sgone','vone1','mpone'),
             ('vone1','sgfull','vone1','mpfull'),('vgpilot','sgdiag','vgpilot','mpdiag')]:
        print(a,b,c,e,end=' ')
        for h in ['h0','h1','h2']:
            u=binaries[a,h,b];v=binaries[c,h,e]
            assert u and v
            same=int(u==v)
            cmp.append([h,a,b,c,e,len(u),len(v),same]);print(same,end='')
        print()
    save(l/'equality.csv','h run_a path_a run_b path_b bytes_a bytes_b equal',cmp,task)
    save(l/'tools.csv','path sha',[[str(p),sha(p)]for p in (tool,db,otool)],task)
    print(len(table),'bodies',len(bytext),'unique, counts by scan',*[sum(row[i]for row in table)for i in range(4,10)])
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);inventory(task,tag)
