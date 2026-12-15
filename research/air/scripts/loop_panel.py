"""Apple typed loop preparation and reduction on matched stock and prefix MSC libraries."""
from pathlib import Path
import sys,re,os,hashlib,shutil,json,struct,subprocess
from collections import Counter
from types import FunctionType
from statistics import median
root=Path(__file__).resolve().parents[2]
sys.path.insert(1,str(root/'direct/scripts'))
import attr_capture as ac
import prefix_device as pd
from container_air import unwrap,pack
work=root/'air/artifacts/loop'
raw=root/'air/raw/loop'
for p in (work,raw):p.mkdir(exist_ok=True)
save,rows,sha=ac.u.save,ac.u.rows,ac.sha
targets=pd.hashes()
assert len(targets)==20
routes=['stock','prefix']
chains={'closed':'loop-simplify,lcssa','lsr':'loop-reduce'}
def source(h,arm):
    assert h in targets and arm in routes
    return pd.ss.paths(h,'msc','stock') if arm=='stock' else pd.library(h+'-all','msc')
def lib(h,arm,mode):
    return work/h/(arm+'-'+mode+'.metallib')
def metal():
    return Path(shutil.which('metal-opt') or Path(subprocess.check_output(['xcrun','-f','metal-as'],text=True).strip()).with_name('metal-opt'))
def word(b):
    if b[:4]==bytes.fromhex('dec0170b'):
        i,n=struct.unpack_from('<II',b,8);b=b[i:i+n]
    assert b[:4]==b'BC\xc0\xde'
    return b
def invoke(data,mode,cmd=None):
    args=[metal(),'-debug-pass-manager','-passes='+chains[mode],*(cmd or []),'-o','-','-']
    rec=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if rec.returncode:print(rec.stderr.decode()[-300:])
    rec.check_returncode()
    return word(rec.stdout),rec.stderr
def typed(data):
    return subprocess.check_output([metal(),'-S','-passes=verify','-o','-','-'],input=data).decode()
def edges(t):return Counter(re.findall(r'call [^@\n]+@([^(\n]+)\(',t))
def metrics(s):
    return Counter(re.findall(r'^  (?:%[-.$\w]+ = )?([a-z0-9]+) ',s,re.M))
def build(task):
    stats=[];counts=[]
    signature=sha(metal())
    for j,h in enumerate(targets):
        for arm in routes:
            p=source(h,arm);orig=p.read_bytes()
            d=work/h
            if task=='run':d.mkdir(exist_ok=True)
            for mode in ['orig',*chains]:
                dst=lib(h,arm,mode)
                trace=raw/(h+'-'+dst.stem+'.trace')
                ll=dst.with_suffix('.ll')
                if mode=='orig':
                    dst=p;nr=0
                elif task=='run' and not dst.exists():
                    if h=='230256e20bfd61ab' and arm=='stock':
                        prior=ac.path('sibling-msc','apple-'+mode)
                        assert sha(p)==sha(ac.path('sibling-msc','apple-orig'))
                        shutil.copyfile(prior,dst)
                        shutil.copyfile(ac.logs/('sibling-msc-apple-'+mode+'.trace'),trace)
                    else:
                        bc,log=invoke(unwrap(orig),mode)
                        trace.write_bytes(log)
                        dst.write_bytes(pack(orig,bc))
                if mode!='orig':
                    body=trace.read_text()
                    assert body.count('Running pass: LCSSAPass')==body.count('Running pass: LoopSimplifyPass')==1
                    nr=body.count('Running pass: LoopStrengthReducePass')
                    assert (nr>0)==(mode=='lsr')
                if task=='run' and not ll.exists():ll.write_text(typed(unwrap(dst.read_bytes())))
                t=ll.read_text()
                if mode=='orig':
                    calls=edges(t)
                    md=[x for x in t.splitlines() if x.startswith(('!air.','define '))]
                assert calls==edges(t) and [x for x in t.splitlines() if x.startswith(('!air.','define '))]==md
                m=metrics(t)
                fields='br phi getelementptr icmp mul add shl lshr and or call'.split()
                stats.append([h,arm,mode,sha(p),sha(dst),sha(ll),signature,sha(trace) if mode!='orig' else '',nr,
                              *[m[v] for v in fields]])
            counts.append([h,arm,len(calls),sum(calls.values()),calls['air.simd_ballot.i32']])
        print('verified',j+1,h[:4],flush=True)
    save(raw/'build.csv','hash arm mode source library typed metalopt trace lsr '+' '.join(fields),stats,task)
    save(raw/'calls.csv','hash arm symbols calls ballot',counts,task)
if __name__=='__main__':build(sys.argv[1])
