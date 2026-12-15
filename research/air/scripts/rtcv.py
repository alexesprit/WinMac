"""Attribute scalar half widening in the retained compute set, separate from native timing."""
from pathlib import Path
import csv,collections,re,sys,subprocess as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from rt_graph import a as direct,rows,file,sha,root
from passes import optimize,unwrap
from traversal import label,defn,var
a=root/'air/artifacts/rtcv'
r=root/'air/raw/rtcv'
for p in (a,r):p.mkdir(exist_ok=True)
cv='@air.convert.f.f32.f.f16('
def count(text):
    return text.count(cv)-text.count('declare float '+cv)
# Restricted reverse walk. Stop at every phi, load, binary operation with another live value, etc.
piece=re.compile(r'(?:bitcast i16 '+var+r' to half|trunc i32 '+var+r' to i16|(?:and|lshr) i(?:16|32) '+var+r', \d+)$')
call=re.compile(r'call [\w ]*float '+re.escape(cv)+r'half ('+var+r')\)$')
operand=re.compile(var)
def merge(text):
    if not count(text):return text,0,0,0
    pure=re.search(r'declare float '+re.escape(cv)+r'half\).* #(\d+)',text)
    assert pure and re.search(r'^attributes #'+pure[1]+r' = .*\breadnone\b',text,re.M)
    out=text.splitlines()
    aliases={};first={}
    n=unique=folds=0
    for i,line in enumerate(out):
        if label.match(line):first.clear();continue
        if not (m:=defn.match(line)):continue
        k,rhs=m[1],m[2]
        if piece.fullmatch(rhs):
            # Hash-cons only for matching. Do not delete producers or change other uses.
            x=operand.search(rhs)[0]
            aliases[k]=(rhs.replace(x,'_'),aliases.get(x,x))
        if not (c:=call.fullmatch(rhs)):continue
        n+=1
        key=(rhs[:c.start(1)],aliases.get(c[1],c[1]))
        if key in first:
            out[i]='  '+k+' = bitcast float '+first[key]+' to float'
            folds+=1
        else:first[key]=k
    return '\n'.join(out)+'\n',n,folds,len(set(aliases.values()))
def other(code):
    return [code.count('@air.fma.f32(')-code.count('declare float @air.fma.f32('),code.count(' = load '),code.count('call void @air.write_texture')]
def trial(h):
    b=file(h,'.metallib').read_bytes()
    assert sha(file(h,'.metallib'))==rows[h]['libhash']
    text=file(h,'-typed.original.ll').read_text()
    assert unwrap(b)==file(h,'-typed.original.bc').read_bytes()
    graph=(direct/(h+'.ssa')).read_text()
    args=re.findall(r' call dx.op.legacyF16ToF32 \S+ (\S+)',graph)
    dx=file(h,'.dxil.dis').read_text().count('call float @dx.op.legacyF16ToF32(')
    raw=(direct/(h+'-rt.ll')).read_text()
    clean=(direct/(h+'-rt-final.ll')).read_text()
    same,n,folds,_=merge(text)
    path=a/(h+'-early')
    if not path.with_suffix('.ll').exists():
        lib,early=optimize(b,'function(early-cse)')
        path.with_suffix('.metallib').write_bytes(lib)
        path.with_suffix('.ll').write_text(early)
    early=path.with_suffix('.ll').read_text()
    assert count(same)==count(text)-folds
    return [h,rows[h]['family'],len(args),len(set(args)),dx,count(raw),count(clean),count(text),n,count(same),count(early),
        *other(text),*other(early),sha(path.with_suffix('.ll')),sha(path.with_suffix('.metallib'))]
def inventory():
    table=r/'calls.csv'
    done={x['hash'] for x in csv.DictReader(table.open())} if table.exists() else set()
    with table.open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow('hash family ssa distinct dxil raw clean msc recognized same early fma loads writes fma_e loads_e writes_e early_ir early_lib'.split())
        for h in rows.keys():
            if h in done:continue
            rec=trial(h);w.writerow(rec);done.add(h)
            if len(done)<=5 or len(done)%20==0:print(len(done),rec[:-2],flush=True)
def lookup(name='calls'):
    return {x['hash']:x for x in csv.DictReader((r/(name+'.csv')).open())}
def report():
    table=lookup()
    for fam in ['Resolve','Gather']:
        group=[q for q in table.values() if q['family']==fam]
        if not group:continue
        print(fam,len(group))
        for name in list(group[0])[2:-2]:
            comp={'fma_e':'fma','loads_e':'loads','writes_e':'writes','fma':'fma','loads':'loads','writes':'writes'}.get(name,'msc')
            x=[int(q[name]) for q in group]
            print(name,sum(x),'changed',sum(a!=int(q[comp]) for a,q in zip(x,group)))
        for name in ['same','early']:
            diffs=collections.Counter(int(q[name])-int(q['clean']) for q in group)
            print(name,'vs direct cleaned',diffs.most_common(8))
if __name__=='__main__':
    for name in sys.argv[1:]:{'inventory':inventory,'report':report}[name]()
