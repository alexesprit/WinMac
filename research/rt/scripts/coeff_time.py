"""Reuse strict archive hits, simultaneous references and calibrated 8-dispatch probes."""
from coeff_device import *
from statistics import median
runner=directory/'timer'
def build_timer():
    source=(space/'timer.mm').read_text();marker='#include "../../replay/src/archive.h"'
    assert source.count(marker)==1 and 'MTLPipelineOptionFailOnBinaryArchiveMiss' in source
    path=runner.with_suffix('.mm')
    path.write_text(source.replace(marker,(rt/'sibling_reload.inc').read_text()))
    sp.run(['xcrun','clang++','-std=c++17','-O2','-fobjc-arc','-I',space,'-I',rt,'-I',td.dest,
            '-framework','Foundation','-framework','Metal',path,'-o',runner],check=True)
def table(p):return list(csv.DictReader(p.open()))
def compare(mode,key,stage,first,libs,paths,suffix,rep=8):
    os.environ['SIBLING_ARCHIVES']=str(first)
    data=[];checked=[]
    for order in ('a','b'):
        tag=f'{suffix}-{stage}-{key}-{order}'
        p=results/tag;seq=libs if order=='a' else libs[::-1]
        with redirect_stdout(io.StringIO()):
            stats=device(mode,tag,key,256,seq,rep,True,paths,runner)
        assert len(stats)==len(libs)
        times=table(p/'device.csv')
        def vec(name):
            vals=[float(z['us']) for z in times if int(z['index'])==seq.index(name) and int(z['trial'])>0]
            assert len(vals)==rep and min(vals)>0
            return vals
        parent=vec(libs[0])
        for i,v in enumerate(stats):
            name=v[1];archive=name+'.metallib.archive'
            assert sha(first/archive)==sha(p/archive)
            assert v[12]==sha(first/(archive+'.bin')) and v[14]==rep+1
            samples=vec(name);paired=median(100*(x/y-1) for x,y in zip(samples,parent))
            checked.append([key,stage,order,name,v[11],v[12],v[10],rep,round(median(samples),4),round(paired,3)])
            data.append([name,round(median(samples),2),round(paired,1)])
    p=results/f'{suffix}-{stage}-{key}.csv'
    head='case stage order kernel bytes native sha292 samples us paired_pct'.split()
    if mode=='gpu':
        with p.open('w') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(checked)
    assert [head,*[list(map(str,x)) for x in checked]]==list(csv.reader(p.open()))
    print(stage,key,[(k,round(median(u for n,u,v in data if n==k),2),[v for n,u,v in data if n==k]) for k in libs],flush=True)
def measure(mode,key):
    for stage in host.stages:
        libs=[stage]+[stage+'-'+k for k in ['copy','middle','peel','pred']]
        compare(mode,key,stage,results/'pilot-eight',libs,pool(),'time')
if __name__=='__main__':
    if sys.argv[1]=='build':build_timer()
    else:
        for key in sys.argv[2:] or profiles:measure(sys.argv[1],key)
