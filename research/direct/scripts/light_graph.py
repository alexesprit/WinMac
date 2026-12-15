"""Export and inventory independent graphs for the existing PR68/71 runs."""
from module_build import d,r,exe,data,run,root,sys,sp
import csv,re
from collections import Counter,defaultdict
a=root/'replay/artifacts'
hashes={'hair':'0a5ecfee6b79e13b','nohair':'5cf00dc39042edaf'}
def emit(name,votes):
    import os
    key=f'light-{name}-{votes}'
    file=d/(key+'.ssa')
    env=dict(os.environ,STUDY_SSA=str(file),STUDY_VOTES=str(votes),STUDY_DEMAND='1',STUDY_LDS='off',STUDY_READERS='off',STUDY_SCOPE='off')
    with (r/(key+'.log')).open('w') as log:
        sp.run([exe,data/(hashes[name]+'.cdxil')],env=env,stdout=log,stderr=sp.STDOUT,check=True)
    return file
def inventory(p,ref=None):
    text=p.read_text()
    rows=[q.split() for q in text.splitlines()]
    defs={k:a for k,*a in rows if k[0] in 'cv' and k[1:].isdigit()}
    counter=Counter()
    ops=Counter()
    def param(k):
        row=defs[k]
        if k[0]=='c':
            if row[1]=='undef':return '_'
            if row[1]=='record':return str(tuple(int(param(x)) for x in row[2:]))
            return row[2]
        if row[0]!='dx.types.Handle':return '*'
        if row[2]=='dx.op.annotateHandle':return param(row[-1]).replace(' ','')
        return 'slot'
    for k,rec in defs.items():
        if rec[1]!='call':continue
        ty,_,fn,opcode,*args=rec
        ops[fn]+=1
        counter[fn[6:],param(opcode),' '.join(map(param,args))]+=1
    print(p.stem,rows[0],len(counter),len(ops),sum(ops.values()))
    if ref:
        expected=Counter(re.findall(r'\bcall [^@\n]+@(dx\.op\.[^(]+)\(', (a/(ref+'.dxil.dis')).read_text()))
        assert ops==expected,(ops-expected,expected-ops)
    with (r/(p.stem+'-ops.csv')).open('w') as out:
        w=csv.writer(out);w.writerow(['op','code','arguments','count'])
        for key,n in sorted(counter.items()):w.writerow([*key,n])
if __name__=='__main__':
    for name,votes,ref in [('hair',0,'A-hair'),('hair',2,'hair-v2'),('nohair',0,'A-nohair')]:
        inventory(emit(name,votes),ref)
