"""Probe reuse only on fully immutable, privately constructed pointer storage."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'agx/scripts'))
from base_alias import *
from bank_lib import blocks
out=root/'air/artifacts/table';notes=root/'air/raw/table'
for d in (out,notes):d.mkdir(exist_ok=True)
def inputs_for(n,m):return ordinary('device',n,m)
def mark(t,when):
    assert when in ('never','second','both')
    if when=='never':return t
    loads=pointer(t);assert len(loads)==2 and '!invariant.load' not in t
    assert t.count(' = getelementptr inbounds %struct.Table,')==1
    assert loads[0].split(' = ')[1]==loads[1].split(' = ')[1]
    assert t.index(loads[0])<t.index('barrier(')<t.index(loads[1])
    fresh=1+max(map(int,re.findall(r'^!(\d+) =',t,re.M)))
    for line in loads[1 if when=='second' else 0:]:
        assert '%ref, align 8' in line
        t=t.replace(line,line+f', !invariant.load !{fresh}')
    return t+f'!{fresh} = !{{}}\n'
def fold(t):
    # The in-memory field is initialized once and never written, on either CPU or GPU.
    a,b=pointer(t)
    assert a.split(' = ')[1]==b.split(' = ')[1]
    assert a.split()[0]=='%0' and t.count(b)==1 and 'volatile' not in t
    k=int(b.split()[0][1:])
    code=t.replace(b+'\n','')
    def rename(m):
        i=int(m[1])
        return '%'+str(0 if i==k else i-(i>k))
    return re.sub(r'%(\d+)\b',rename,code)
def opt(t,mode):
    return sp.check_output([ba.metalopt,'-S','-passes='+mode,'-o','-','-'],input=t.encode()).decode()
def core(s):
    # Ignore numbering and clang's synthesized local names only.
    z={};tag=s[s.index('entry:'):s.index('\n}')]
    return re.sub(r'%(?!struct\.Table)[-.\w]+',lambda m:'%'+str(z.setdefault(m[0],len(z))),tag)
def passes(task):
    data=[]
    for n,m in cases():
        e=inputs_for(n,m)
        _,t=ba.original('audit',e)
        held=opt(fold(t),'verify')
        assert len(pointer(held))==1
        msl=cached(n,m).path('ll').read_text()
        assert core(held)==core(msl)
        for tag in ('never','second','both'):
            q=mark(t,tag)
            for mode in ['verify','function(gvn)','function(early-cse)','function(early-cse<memssa>)']:
                a=opt(q,mode)
                p=out/(e.name+'-'+tag+'-'+mode+'.ll')
                if task=='run' and not p.exists():p.write_text(a)
                assert p.read_text()==a
                assert a.count('tail call void @air.')==1
                data.append([e.name,n,m,tag,mode,len(pointer(a)),a.count('!invariant.load'),a.count(' = load '),int(core(a)==core(msl)),sha(p)])
    save(notes/'passes.csv','name n scope promise pass pointers flags loads held hash',data,task)
    print('passes',Counter((q[3],q[4],q[5]) for q in data))
variants=('repack','held','gvn','flag','proof')
def edited(t,tag):
    if tag=='repack':return t
    if tag=='held':return fold(t)
    if tag=='gvn':return opt(t,'function(gvn)')
    if tag=='flag':return mark(t,'both')
    if tag=='proof':return opt(mark(t,'both'),'function(gvn)')
    raise ValueError(tag)
class Library(Example):
    def path(self,ext):
        return out/(self.name+'.'+('metallib' if ext=='metal' else ext))
def result(e,tag):return Library(e.name+'-'+tag,'',e.readout)
def assemble_one(task,e,tag):
    b,t=ba.original('audit',e)
    r=result(e,tag);u=edited(t,tag)
    if task=='run' and not r.path('metallib').exists():
        ba.ballot.flat(dest/e.name,out/r.name,u)
    actual=r.path('ll').read_text()
    assert ba.render(ba.unwrap(r.path('metallib').read_bytes()))==actual==opt(u,'function(dce)')
    assert blocks(r.path('metallib'))==blocks(e.path('metallib'))
    assert [l for l in t.splitlines() if l.startswith('define ')]==[l for l in actual.splitlines() if l.startswith('define ')]
    return [r.name,tag,len(pointer(actual)),actual.count('!invariant.load'),sha(b),sha(r.path('ll')),sha(r.path('metallib'))]
def build(task):
    data=[assemble_one(task,inputs_for(n,m),k) for n,m in cases() for k in variants]
    save(notes/'build.csv','name variant pointers flags source text lib',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'passes':passes,'build':build}[step](task)
