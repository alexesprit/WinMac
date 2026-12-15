"""Restrict each test edit to a complete body independently emitted by Apple.
Never open an edited archive under a donor's PSO request.
"""
from elementary import *
from elementary_view import regions,emit,groups
def program(k):return (d/(k+'.bin')).read_bytes()
def catalog():
    db={}
    for label in ('pilot','components','held','blind'):
        rows=list(csv.DictReader((r/(label+'.csv')).open()))
        entries=list(cases(label));assert len(entries)==len(rows)
        for x,info in zip(entries,rows):
            k,mode,order,ops,off=x
            assert k==info['name'] and k not in db and digest(program(k))==info['sha']
            src,check=material(mode,order,ops,off)
            assert (d/(k+'.metal')).read_text()==src
            for j in [0,1]:
                output=(d/f'{k}.{j}.out').read_bytes()
                assert digest(output)==info['result'+str(j)]
                test(output,j,check)
            db[k]=x
    return db
def scalar(op,j,offset):
    prefix='h'+str(offset) if offset else 'save' if op=='recip' or j else ''
    return prefix+op+str(j)
def pairs(db):
    for i in range(1,16):
        yield 'exp','mix'+str(i) if i<15 else 'log','op4'
        yield 'rsqrt','invmix'+str(i) if i<15 else 'recip','op4'
    yield 'log','exp','op4'
    yield 'recip','rsqrt','op4'
    for i in range(24):yield 'exp','four'+str(i),'cross'
    for op,off in itertools.product(compact,range(4)):
        for j in [1,2,3]:yield scalar(op,0,off),scalar(op,j,off),'source'
        nxt=compact[(compact.index(op)+1)%len(compact)]
        for j in range(4):yield scalar(op,j,off),scalar(nxt,j,off),'op1'
def predict(db,k,l):
    body=program(k)
    patches=[]
    _,mode,order,ops,off=db[l]
    if mode=='full':
        group,=groups(body)
        for h,op,i in zip(group,ops,order):patches.append((h.pc,emit(op,i,'vector')))
    else:
        h,=regions(body)
        assert h.pattern=='saved' and db[k][-1]==off
        patches.append((h.pc,emit(ops[0],order[0],'saved')))
    predicted=bytearray(body)
    for start,buf in patches:predicted[start:start+len(buf)]=buf
    return bytes(predicted)
def run(execute):
    db=catalog();print('verified control outputs',len(db)*2)
    table=r/('edits.csv' if execute else 'predicted.csv')
    with table.open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow('source donor test status delta seed changed archive result'.split())
        stats=Counter()
        for i,(k,l,which) in enumerate(pairs(db)):
            candidate=predict(db,k,l)
            if candidate!=program(l):
                w.writerow([k,l,which,'miss']);stats[which,'miss']+=1;continue
            diff=changes(program(k),candidate);assert diff
            if which=='source':assert all(j in [29,31] for j,old,new in diff)
            if which=='op4':assert all(j in [34,44,54,64] for j,old,new in diff)
            seed=i%2
            ref=(d/f'{l}.{seed}.out').read_bytes();src=(d/f'{k}.{seed}.out').read_bytes()
            n=sum(a!=b for a,b in zip(memoryview(ref).cast('I'),memoryview(src).cast('I')))
            assert n>0
            status='predicted';hasharc=''
            if execute:
                arc=(d/(k+'.archive')).read_bytes();p=d/(k+'-to-'+l+'.archive')
                original=program(k)
                assert len(original)==len(candidate) and arc.count(original)==1
                amended=arc.replace(original,candidate)
                if not p.exists():p.write_bytes(amended)
                assert p.read_bytes()==amended
                hasharc=digest(amended)
                if not p.with_suffix('.out').exists():
                    actual=invoke(k,p,'load',seed,p.with_suffix('.out'))
                else:actual=p.with_suffix('.out').read_bytes()
                assert actual==ref
                status='executed'
            stats[which,status]+=1
            w.writerow([k,l,which,status,' '.join(str(x[0]) for x in diff),seed,n,hasharc,digest(ref)])
    print(stats)
if __name__=='__main__':run('run' in sys.argv)
