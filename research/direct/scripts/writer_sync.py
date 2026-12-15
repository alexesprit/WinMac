"""Carry a synchronization contract from known complete source graphs only."""
from writer_suite import *
from writer_barriers import readback
from types import FunctionType
import collections
sys.path.insert(0,str(lab/'replay/scripts'))
import shape_bench as bench, shape_check as checker
parent=bench.work
work=out/'sync/shapes'
scores=raw/'sync'
def sequence(graph):
    vals={};result=''
    for line in graph.splitlines():
        row=line.split()
        if len(row)==4 and row[1:3]==['i32','int']:vals[row[0]]=int(row[3])
        if 'dx.op.barrier' in line:
            assert len(row)==6 and row[1:4]==['void','call','dx.op.barrier'] and vals[row[4]]==80
            result+={9:'T',11:'FW'}[vals[row[5]]]
    assert result
    return result
def verifytext(text):
    sync={'wg.barrier(i32 2, i32 1)':'T','wg.barrier(i32 0, i32 1)':'W','atomic.fence(i32 7, i32 4, i32 3)':'F'}
    return ''.join(sync[v] for v in re.findall(r'call void @air\.((?:wg\.barrier|atomic\.fence)\([^)]+\))',text))
def build_one(task,key,graph,source):
    # The annotation is only set when the source synchronization is explicit
    # in the WinMac exporter and the generated call sequence matches it.
    expected=sequence(graph.read_text())
    ir=source.read_text()
    assert verifytext(ir)==expected
    assert ir.startswith('target triple') and ir.count(') {\n')==1
    records=[]
    for variant,code in [('infer',''),('optin',expected),('short',expected[:-1]),('wrong','W'+expected[1:])]:
        assert code!=expected or variant=='optin'
        name=key+'-'+variant
        text='source_filename = "study.ll"\n'+ir
        if code:text=edit(text,') {\n',') "winmac.explicit-sync"="'+code+'" {\n')
        path=work/(name+'.ll')
        p=out/(name+'-sync2')
        log=raw/(p.name+'.log')
        compiler=' llc '+sha(out/'sync/llc')+'\n'
        if task=='run' and (not (p/'typed.ll').exists() or not log.exists() or compiler not in log.read_text()):
            path.write_text(text)
            assert compile_one(name,'sync',path)==[0,0,0,0]
        assert text==path.read_text()==(p/'input.bc').read_text()
        s=log.read_text()
        assert compiler in s
        assert ('Study explicit synchronization' in s)==(variant=='optin')
        assert ('Study sync mismatch' in s)==(variant in ('short','wrong'))
        lib=p/'output.metallib'
        result=verifytext((p/'typed.ll').read_text())
        if variant=='optin':assert result==expected
        if variant=='infer':untagged=sha(lib)
        if variant in ('short','wrong'):assert sha(lib)==untagged
        if variant in ('infer','optin'):
            dst=work/(name+'.metallib')
            if task=='run' and not dst.exists():shutil.copyfile(lib,dst)
            assert sha(dst)==sha(lib)
        records.append([key,variant,sha(graph),sha(source),sha(path),sha(lib),expected,result,result.count('T'),result.count('F')])
    return records
def build(task):
    if task=='run':
        for path in (work,scores):path.mkdir(parents=True,exist_ok=True)
    sources=[parent/'bench-study',parent/'bench-study.m',bench.raw/'counts.csv']
    records=[]
    for h in range(3):
        records+=build_one(task,f'h{h}',base/f'module/h{h}-both.ssa',parent/f'h{h}-ssaBR.ll')
        sources.extend(parent/f'h{h}-{v}.metallib' for v in ('current','srcsrv','ssaBR','msl'))
    for p in sources:
        other=(scores if p.suffix=='.csv' else work)/p.name
        if task=='run' and not other.exists():shutil.copyfile(p,other)
        assert sha(p)==sha(other)
        if p.name=='bench-study':
            if task=='run':shutil.copymode(p,other)
            assert os.access(other,os.X_OK)
    u.save(scores/'compile.csv','shader mode graph source text library sequence final groups fences',records,task)
    print([(r[0],r[1],r[8]) for r in records])
if __name__=='__main__':build(sys.argv[1])
