"""Which distinctions survive a data-flow screen? All changes stay in memory."""
from matrix_pattern import *
def mutations(g):
    def constant(n):
        return next(k for k,v in g.defs.items()if v==('i32','int',str(n)))
    zero,one=constant(0),constant(1)
    def set_arg(key,n,value):
        args=list(g.defs[key]);assert args[n]!=value
        args[n]=value
        return {key:args}
    f=sorted(g.fma)[0];node=g.defs[f]
    yield 'changed-fmad-opcode',0,set_arg(node[3],2,'47')
    yield 'addend-is-multiplicand',0,set_arg(f,-1,node[-3])
    yield 'duplicate-multiplicand',0,set_arg(f,-2,node[-3])
    h=sorted(g.horizontal)[0]
    yield 'repeat-first-component',0,set_arg(h,-1,g.defs[h][-2])
    first,second=sorted(g.chains)[:2]
    _,prev,back,*_=g.chains[first]
    yield 'feedback-redirect',0,set_arg(prev,4,g.chains[second][2])
    outer=g.defs[prev][2]
    yield 'initial-nonzero',0,set_arg(outer,2,one)
    def end_phi(v):
        return singleton([x for x,_ in g.other[g.final[v]]if g.operation(x)=='phi'])
    yield 'last-add-crossed',0,set_arg(end_phi(first),2,g.defs[end_phi(second)][2])
    reductions=g.nodes('half','cast','FpTrunc')
    yield 'rounding-rewired',0,set_arg(reductions[1],-1,g.defs[reductions[0]][-1])
    shift=next(k for k,v in g.defs.items()if v[:3]==('i32','bin','LShr')and g.const(v[-1])==16 and g.block[k]==g.block[prev]and g.bits(v[3])[0]in g.fma)
    yield 'wrong-shift',0,set_arg(shift,-1,zero)
    # These layout and effect changes preserve the recurrence. A positive result
    # is an intentional counterexample to using the structural screen alone.
    source=g.chains[first][3][0][0][0]
    gep=g.defs[g.loadguards[source]][-1]
    yield 'read-index-zero',1,set_arg(gep,-1,zero)
    store=g.nodes('void','store')[0]
    yield 'write-zero',1,set_arg(store,-1,zero)
    barrier=g.nodes('void','call','dx.op.barrier')[0]
    yield 'barrier-disabled',1,set_arg(barrier,-1,zero)
    yield 'swap-every-product',1,{k:[*v[:4],v[5],v[4],v[6]]if k in g.fma else [*v[:3],v[4],v[3]] for k in g.mul|g.fma for v in [g.defs[k]]}
def change(text,patches):
    pieces=[]
    for line in text.splitlines():
        key=line.split()[0]
        pieces.append(' '.join([key,*patches[key]])if key in patches else line)
    return '\n'.join(pieces)+'\n'
def run(task):
    table=[]
    for h,form,category,p in corpus():
        if category!='tile':continue
        text=p.read_text();g=Pattern(text);assert g.identify()=='tiled'
        for name,want,patch in mutations(g):
            mutated=change(text,patch)
            new,kind,why=read_pattern(mutated)
            assert (kind=='tiled')==bool(want),(h,form,name,kind,why)
            table.append([h,form,name,want,kind,why,hashlib.sha256(mutated.encode()).hexdigest()])
    print(len(table),Counter((r[2],r[4])for r in table))
    save(raw/'pattern-mutations.csv','hash origin mutation accepted match reason mutated_sha',table,task)
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);run(task)
