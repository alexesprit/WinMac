"""Independent count hint in DXIL vs after MSC. Keep original matrix ABI."""
from loop_tile import *
sys.path.insert(0,str(root/'air/scripts'))
from tile import select
from passes import write
def stems():
    for h,stem,flags in matrix():
        if stem.startswith('h0-'):yield stem
def convert():
    script=d/'convert.py'
    text=(root/'msc/artifacts/loop/convert.py').read_text()
    old="work=base/'msc/artifacts/loop'"
    assert text.count(old)==1
    script.write_text(text.replace(old,"work=base/'msc/artifacts/loop-matrix'"))
    pending=[s+'-hint' for s in stems() if not (d/(s+'-hint-typed.original.ll')).exists()]
    if pending:
        with (r/'convert.log').open('a') as log:sp.run([sys.executable,script,*pending],stdout=log,stderr=log,check=True)
def check(mode):
    records=list(csv.DictReader((r/'validator.csv').open()))
    assert len(records)==24 and all(q['call']==q['status']=='00000000' and q['diagnostics']=='0' for q in records)
    assert {Path(q['path']).name for q in records}=={stem+'-'+v+'.dxil' for h,stem,opts in matrix() for v in ['base','hint']}
    rows=[]
    for s in stems():
        off=(work/(s+'.dxil.dis')).read_text()
        new=(d/(s+'-hint.dxil.dis')).read_text()
        assert off==(d/(s+'-base.dxil.dis')).read_text()
        def clean(text):
            a,b=re.findall(r'^(!\d+) = distinct !\{!\d+, (!\d+)\}$',text,re.M)[0]
            assert text.count(', !llvm.loop '+a+'\n')==1
            prop=b+' = !{!"llvm.loop.unroll.count", i32 2}\n'
            node=a+' = distinct !{'+a+', '+b+'}\n'
            assert node in text and prop in text
            return text.replace(', !llvm.loop '+a+'\n','\n').replace(node,'').replace(prop,'')
        strip=lambda t:re.sub(r'^; shader hash: [0-9a-f]+$','',t,flags=re.M)
        assert strip(off)==strip(clean(new))
        baseline=(work/(s+'-typed.original.ll')).read_text()
        hint=(d/(s+'-hint-typed.original.ll')).read_text()
        expected,stats,desc=select(baseline,2)
        print(s,desc,hint.count('llvm.loop.unroll'),hint.count('!llvm.loop'),flush=True)
        if not desc:continue
        assert clean(hint)==baseline
        assert list(filter(str.strip,hint.splitlines()))==list(filter(str.strip,expected.splitlines()))
        if mode=='build' and not (d/(s+'-air.metallib')).exists():
            write(str(work/s),str(d/(s+'-air')),'verify',expected)
        a,b=[d/(s+'-'+q+'.metallib') for q in ('hint','air')]
        rows.append([s,len(off),len(new),desc['trips'],desc['loads'],desc['fmas'],sha(a),sha(b),int(sha(a)==sha(b))])
    if mode in ('build','audit'):
        assert len(rows)==4
        data=[['case','off','hint','trips','lds','fma','converter','repack','same']]+[list(map(str,v)) for v in rows]
        path=r/'converted.csv'
        if mode=='build':
            with path.open('w') as f:csv.writer(f).writerows(data)
        assert list(csv.reader(path.open()))==data
if __name__=='__main__':
    if sys.argv[1]=='convert':convert()
    else:check(sys.argv[1])
