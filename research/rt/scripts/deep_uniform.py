"""Characterize non-finite operations before admitting deep synthetic workloads."""
from deep_gate import *
def matrix(slot=280):
    return [buf(slot,j*20,1.) for j in range(3)]
def candidates():
    yield 'ident',inputs(1)+matrix()
    yield 'rot',inputs(1)+[buf(280,i,1) for i in [4,24,32]]
def score(p,z):
    issues=Counter();stats=Counter()
    warning=Counter()
    for l in z.stderr.splitlines():
        if l.startswith('nonfinite cmp'):warning[p.at[l.split()[2]]]+=1
        elif l.startswith('v') and l.endswith(('nan','inf')):
            k=l.split()[0];ty,op,*args=p.d[k]
            if ty=='float' and op not in ['cast','select']:
                issues[p.at[k]]+=1
                if op=='call' and args[0]=='dx.op.unary.f32':stats[p.lit(args[1])]+=1
                elif op=='bin' and args[0]=='SDiv':stats[-1]+=1
    return [sum(warning.values()),sum(issues.values()),dict(stats),dict(warning),dict(issues)]
def trial(key,items,p=None):
    if p is None:p=Resolve(focus)
    with redirect_stdout(io.StringIO()):z=run(key,2,1,99999,True,items)
    q=score(p,z)
    if z.returncode:
        print(key,z.returncode,[l for l in z.stderr.splitlines() if l.startswith('group')][:3])
    else:
        print(key,check(raw/key,1))
    print(q[0:4],list(q[4].items())[:5])
    return q
if __name__=='__main__':
    for name,items in candidates():trial(name,items)
