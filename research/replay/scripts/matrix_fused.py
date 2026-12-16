"""Compare the same replay output to stored WinMac and a fused-half source model."""
from matrix_device import *
def oracle():
    text=fixture_host(True)
    r=text[text.index('static void reference(Params'):text.index('static void run(int h,')]
    init=text[text.index('    uint32_t seed = 365;'):text.index('    NSData *savedB = test')]
    return '''#include <stdio.h>
#include <assert.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
'''+text[text.index('typedef _Float16 H;'):text.index('static id<MTLDevice> dev;')]+r+'''
static void prepare(H *A,H *B,int m,int k,int n,int mode){
'''+init+'\n}\n'+(src/'matrix_fused.inc').read_text()
def benchmark(task,tag):
    d=data/tag;l=raw/tag
    if task=='run':
        for p in (d,l):p.mkdir(exist_ok=True)
    path=d/'oracle.c';exe=d/'oracle'
    assign(task,path,oracle())
    cc=['xcrun','clang','-O3','-ffp-contract=off','-Wall','-Werror',str(path),'-o',str(exe)]
    if task=='run'and not exe.exists():sp.run(cc,check=True)
    assign(task,l/'compiler.json',json.dumps(dict(cmd=cc,src=sha(path),exe=sha(exe)),indent=2))
    return exe
def examine(task,tag,label):
    exe=benchmark(task,tag)
    saved=raw/label;log=raw/tag
    plan=[r.split()for r in (saved/'plan.txt').read_text().splitlines() if r.split()[-2]=='-1']
    dims=lambda r:list(map(int,r[2:8]+[r[-1]]))
    inp=''.join(' '.join(map(str,dims(r)))+'\n'for r in plan if r[0]=='0')
    assign(task,log/(label+'.in'),inp)
    p=log/(label+'.bin')
    if task=='run'and not p.exists():
        q=sp.run([exe],input=inp.encode(),capture_output=True,check=True,timeout=240)
        assign(task,p,q.stdout)
        assign(task,log/(label+'.counts'),q.stderr)
    table=[];totals=defaultdict(Counter)
    with p.open('rb')as ref,(saved/'outputs.bin').open('rb')as f:
        for r in plan:
            h,m,k,n,z,mode,reps=dims(r);size=2*m*n
            key=r[1]
            got=f.read(size);expect=f.read(size)
            if r[0]=='0':
                old=ref.read(size);fused=ref.read(size)
                control=got;shape=dims(r)
            assert len(got)==len(expect)==len(old)==len(fused)==size
            assert dims(r)==shape and expect==old
            dif,nf,zero,ulp,absolute,*first=error_metrics(got,fused)
            badnan=sum(a!=b and min(a&32767,b&32767)>31744 for a,b in zip(memoryview(got).cast('H'),memoryview(fused).cast('H'),strict=True))if nf else 0
            host=error_metrics(got,control)[0]
            totals[key].update(words=m*n,wrong=dif,nans=badnan,zeros=zero,other=dif-badnan-zero,vs_host=host)
            table.append([key,*shape,m*n,dif,nf,badnan,zero,ulp,absolute,*first,host,hashlib.sha256(got).hexdigest()])
        assert not f.read(1)and not ref.read(1)
    save(log/(label+'.csv'),'key h m k n slice mode reps words fused nonfinite nans zeros max_ulp max_abs first actual expected vs_current hash',table,task)
    save(log/(label+'-sum.csv'),'key words fused nans zeros other vs_current',[[k,*v.values()]for k,v in totals.items()],task)
    print((log/(label+'.counts')).read_text().strip())
    print((log/(label+'-sum.csv')).read_text().strip())
if __name__=='__main__':
    task,tag,*labels=sys.argv[1:];locations(task)
    for label in labels:examine(task,tag,label)
