"""Only re-emit programs with live repairs to request rejection evidence."""
from demand_census import root,extract,exe,data
from pathlib import Path
import os,subprocess as sp,struct,re,csv,sys,hashlib,json,tempfile
from collections import Counter
sys.path.insert(0,str(root/'air/scripts'))
from loop_panel import save,rows,sha
base=root/'msc/artifacts/residual'
log=root/'msc/raw/residual'
def digest(b):return hashlib.sha256(b).hexdigest()
def analyze(h,task,row):
    stats=log/(h+'.json')
    trace=log/(h+'.log')
    if task=='run' and not stats.exists():
        with tempfile.TemporaryDirectory(dir=base)as d:
            path=Path(d)/'out.dxil';capture=Path(d)/'recording'
            env=dict(os.environ,STUDY_VOTES='2',STUDY_DEMAND='1',STUDY_TRACE='1',RECORD_MODULES=str(capture))
            inp=data/(h+'.cdxil')
            with trace.open('wb')as f:
                sp.run([exe,inp,path],env=env,timeout=90,check=True,stdout=f,stderr=f)
            dx=path.read_bytes()
            if h=='f8425d3c03df62a0':assert dx==(root/'replay/artifacts/demand.dxil').read_bytes()
            modules=[]
            with capture.open('rb')as file:
                while header:=file.read(64):
                    size,*v=struct.unpack('<8Q',header)
                    raw=file.read(size);assert len(raw)==size
                    modules.append([digest(raw),*v])
            stats.write_text(json.dumps(dict(compiler=sha(exe),source=sha(inp),bytes=len(dx),log=sha(trace),
                                    dxil=digest(dx),returned=digest(extract(dx)),modules=modules),indent=2))
    info=json.loads(stats.read_text())
    assert sha(exe)==info['compiler'] and sha(data/(h+'.cdxil'))==info['source'] and sha(trace)==info['log']
    assert info['bytes']==int(row['bytes'])
    chunks=re.split(r'^written f16=\d+ barriers=\d+\s*$',trace.read_text(),flags=re.M)
    assert len(chunks)==len(info['modules'])+1,(h,len(chunks),len(info['modules']))
    eligible=[]
    for raw,m in zip(chunks[:-1],info['modules'],strict=True):
        if m[0]!=info['returned']:continue
        assert m[-2:]==[int(row['signed']),int(row['removed'])]
        records=re.findall(r'^keep=(\d+) from=Inst\((\d+)\) user=(\d+) (.+)$',raw,re.M)
        assert len(records)==m[-2]-m[-1],(h,m,len(records))
        eligible.append(records)
    assert eligible
    def classify(r):
        op=r[3]
        return re.match(r'^(\w+\(\w+|\w+)',op).group(0).replace('(','.')
    assert len({tuple(sorted(map(classify,v)))for v in eligible})==1
    return [[h,row['touch'],classify(v),*v,info['returned'],len(eligible)]for v in eligible[0]]
def panel(task):
    if task=='run':
        for p in base,log:p.mkdir(exist_ok=True)
    refs=rows(root/'msc/raw/demand-count.csv')
    assert len(refs)==217
    kept=[]
    for rec in refs:
        if rec['signed']==rec['removed']:continue
        kept.extend(analyze(rec['hash'],task,rec))
    assert len(kept)==1345
    save(log/'rejections.csv','program touch category corrected value user operation module matches',kept,task)
    for tag,group in [('all',kept),('active',[v for v in kept if float(v[1])>0])]:
        print(tag,len(group),len({v[0] for v in group}),Counter(v[2]for v in group).most_common(18))
def changed(task):
    entries=[]
    for src,_,_,now in csv.reader((root/'replay/raw/2240-pr45-files.tsv').open(),delimiter='\t'):
        before=sp.check_output(['git','rev-parse','fae81fc:'+src],text=True,cwd=root).strip()
        entries.append([src,before,now,int(before==now)])
    save(log/'pr45.csv','file previous current unchanged',entries,task)
if __name__=='__main__':
    task,=sys.argv[1:]
    assert task in ('run','audit')
    panel(task);changed(task)
