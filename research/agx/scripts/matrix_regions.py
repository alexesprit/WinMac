"""Bounded archived G17S candidates. No attempt to step unknown instructions.
The masks filter false positives, not all encodings are known. Never apply an edit
to the deployment shaders. Retain full patterns locally for later cross-checks.
"""
from matrix_probe import *
from matrix_mixed import plan
op=re.compile(rb'[\xA0\xA4\xAB\xAF]')
def scan(body):
    for match in op.finditer(body):
        off=match.start()-6
        if off<0 or off%2 or body[off]&7!=7 or body[off+2]&7!=5:continue
        sg=body[off+6]in (0xab,0xaf)
        size=14 if sg else 10
        b=body[off:off+size]
        ok=len(b)==size
        if sg:
            ok=ok and b[0]&0x67==0x27 and b[4]in (0x20,0x28,0x40,0x48)and b[5]in (0xa0,0x20)
            ok=ok and b[7]&7==2 and b[9]in(2,6,8) and b[11]==0
            desc='sg-h'if b[6]==0xab else 'sg-f'
        else:
            ok=ok and b[0]&0x77==0x27 and b[4]in (0x22,0x2a) and b[5]&0xf9==0
            ok=ok and b[7]&0x9f==2 and b[8]&0xf5==0 and b[9]&1==0
            desc='tile'
        yield off,b,(desc if ok else 'rejected')
def background():
    yield from (agx/'artifacts/corpus').glob('*.bin')
    for item in ('air','rt','msc','replay'):
        for p in (root/item/'artifacts').rglob('*.archive.bin'):
            if data not in p.parents:yield p
def classify(task,tag):
    d,l=dirs(task,tag)
    count=[];evidence=[]
    def collect(label,file,expected,ref=''):
        body=file.read_bytes()
        candidates=list(scan(body));groups=Counter(x[-1]for x in candidates)
        n=sum(v for k,v in groups.items()if k!='rejected')
        old,cf,_,_,_=census(body) if label!='background'else ('','',0,0,0)
        row=[label,str(file.relative_to(root)),sha(file),len(body),ref,expected,n,
             groups['sg-h'],groups['sg-f'],groups['tile'],groups['rejected'],old,cf]
        count.append(row)
        for i,b,t in candidates:evidence.append([row[1],i,t,b.hex()])
        return candidates
    for prog in programs0():
        name,kind,t,u,m,n,k,c,add,mode,coop=prog
        expect=c if kind=='sg'else (m*n*k//512 if t=='f'else((m+15)//16)*(n//16)*(k//16))
        collect('ladder',native/'ladder2'/(name+'.bin'),expect,kind)
    for kind in ('sg','mp'):
        mix,types=plan(kind)
        for r in mix:
            name=r[0];t,v=types[name]
            rec=collect('mixed',native/('mix'+kind+'1')/(name+'.bin'),1,kind)
            (i,b,lbl),=[a for a in rec if a[-1]!='rejected']
            x,y=(b[10]&4,b[8]&8)if kind=='sg'else(b[6]&4,b[7]&64)
            assert bool(x)==(t=='h') and bool(y)==(v=='h')
            if kind=='mp':assert bool(b[8]&8)==(r[9]==4)
    for r in rows(record/'bodies1/bodies.csv'):
        name=r['name']
        # Presence expected from source. Unroll and fallback choices are unknown.
        positive=name.startswith(('sg','mp'))or name=='mxpair'
        collect('replay',root/r['path'],'+'if positive else 0,name)
    # Audit a frozen set. Later unrelated research builds may add files.
    files=sorted(background()) if task=='run'else [root/r['file']for r in rows(l/'inventory.csv')if r['label']=='background']
    for f in files:collect('background',f,'?')
    save(l/'inventory.csv','label file sha bytes source expected candidates half_sg float_sg tensor rejected old cf',count,task)
    save(l/'regions.csv','file offset kind bytes',evidence,task)
    for label in ('ladder','mixed','replay','background'):
        panel=[r for r in count if r[0]==label]
        mismatched=[r for r in panel if r[5]!='?'and (r[6]==0 if r[5]=='+'else r[6]!=r[5])]
        print(label,'files',len(panel),'unique',len(set(r[2]for r in panel)),'size',sum(r[3]for r in panel),
              'positives',sum(r[6]>0 for r in panel),'unexpected',len(mismatched),
              'fields',*[sum(r[i]for r in panel)for i in range(6,11 if label=='background'else 13)])
        if mismatched:print('e.g.',mismatched[0][1:2],mismatched[0][4:9])
    print('bg-hit',[(r[1],r[6])for r in count if r[0]=='background'and r[6]!=0][:3])
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);classify(task,tag)
