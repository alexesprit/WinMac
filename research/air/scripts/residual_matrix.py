"""Only the controlled final MatMul repairs, with a no-edit reassembly for each arm."""
from residual_pair import *
sys.path.insert(0,str(root/'replay/scripts'))
import guarded as runner
import guarded_edge
from statistics import median
import shutil
panel=data/'matrix';raw=out/'matrix'
cases={
    'demand':runner.a/'demand.metallib',
    'source':runner.libs['candidate'],
    'directgraph':runner.libs['ssa'],
    'typed':runner.libs['air']}
def rewriter(text,direct):
    nodes=dict(re.findall(r'^  (%[\w.]+) = (.+)$',text,re.M))
    def args(v,exp):
        m=re.fullmatch(exp.replace('VAL',r'(%[\w.]+)'),nodes.get(v,''))
        assert m,(v,exp,nodes.get(v))
        return m.groups()
    changes=[]
    for node,instruction in nodes.items():
        if not re.fullmatch(r'select i1 %[\w.]+, i32 %[\w.]+, i32 %[\w.]+',instruction):continue
        test,corrected,native=args(node,'select i1 VAL, i32 VAL, i32 VAL')
        if not nodes.get(test,'').endswith(', 2139095040') or not nodes.get(native,'').startswith('zext i16 '):continue
        absolute,=args(test,'icmp ugt i32 VAL, 2139095040')
        word,=args(absolute,'and i32 VAL, 2147483647')
        f,=args(word,'bitcast float VAL to i32')
        a,b=args(f,'fadd float VAL, VAL')
        for v in a,b:args(v,r'call (?:reassoc nsz arcp contract afn )?float @air\.convert\.f\.f32\.f\.f16\(half VAL\)')
        bits,=args(native,'zext i16 VAL to i32')
        trunc,=args(bits,'bitcast half VAL to i16')
        assert args(trunc,'fptrunc float VAL to half')==(f,)
        if direct:
            quiet,sign=args(corrected,'or i32 VAL, VAL')
            pay,=args(quiet,'or i32 VAL, 32256')
        else:
            mixed,=args(corrected,'or i32 VAL, 32256')
            pay,sign=args(mixed,'or i32 VAL, VAL')
        ss,=args(sign,'and i32 VAL, 32768')
        assert args(ss,'lshr i32 VAL, 16')==(word,)
        payload,=args(pay,'and i32 VAL, '+('1023' if direct else '511'))
        assert args(payload,'lshr i32 VAL, 13') in [(absolute,),(word,)]
        changes.append([node,a,b,f,test,corrected,native])
        text=once(text,f'  {node} = {instruction}\n',f'  {node} = or i32 {native}, 0\n')
    assert len(changes)==16
    return text,changes
def setup(task):
    if task=='run':
        for d in panel,raw:d.mkdir(exist_ok=True)
    rows0=[];proof=[]
    for group,p in cases.items():
        direct=group=='directgraph'
        original=p.read_bytes()
        text=sp.check_output([root/'air/scripts/py',root/'air/scripts/residual_dump.py',p],text=True) if direct else lp.typed(unwrap(original))
        edited,changes=rewriter(text,direct)
        proof.extend([[group,*v]for v in changes])
        for label in ['original','repacked','native']:
            q=panel/f'{group}-{label}.metallib'
            if label=='original':lib=original
            else:
                inp=q.with_suffix('.ll')
                assign(task,inp,text if label=='repacked' else edited)
                if direct:
                    run=sp.run([root/'air/scripts/py',root/'air/scripts/fc_direct.py',inp],capture_output=True,check=True)
                    contents=lp.word(run.stdout)
                    assert contents==unwrap(original) or label=='native'
                else:contents=assemble(inp.read_text())
                lib=pack(original,contents)
            assign(task,q,lib)
            rows0.append([group,label,sha(p),sha(q),len(lib),int(lib==original)])
            print(group,label,*rows0[-1][-2:])
    save(raw/'chains.csv','case selected left right sum predicate repair native',proof,task)
    save(raw/'modules.csv','case mode input output bytes same',rows0,task)
if __name__=='__main__' and sys.argv[2]=='build':setup(sys.argv[1])
