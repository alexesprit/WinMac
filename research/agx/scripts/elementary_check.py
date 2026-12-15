"""Recheck byte edits and the hash and result attached to every experiment."""
from elementary_edits import *
from elementary_view import patterns
def check():
    db=catalog()
    edits,pred=[list(csv.DictReader((r/k).open())) for k in ['edits.csv','predicted.csv']]
    tests=list(pairs(db))
    assert len(tests)==len(edits)==len(pred)==168
    for i,((k,l,t),row,z) in enumerate(zip(tests,edits,pred)):
        p=d/(k+'-to-'+l+'.archive')
        orig,actual=(d/(k+'.archive')).read_bytes(),p.read_bytes()
        assert actual.count(program(l))==1 and orig.count(program(k))==1
        assert actual.replace(program(l),program(k))==orig and predict(db,k,l)==program(l)
        assert row['archive']==digest(actual) and row['status']=='executed'
        assert row|{'archive':'','status':'predicted'}==z
        diff=changes(program(k),program(l));assert row['delta'].split()==[str(j) for j,a,b in diff]
        seed=i%2
        assert (row['source'],row['donor'],row['test'],int(row['seed']))==(k,l,t,seed)
        a,b=[(d/f'{x}.{seed}.out').read_bytes() for x in [k,l]]
        assert b==p.with_suffix('.out').read_bytes() and row['result']==digest(b)
        assert int(row['changed'])==sum(a[j:j+4]!=b[j:j+4] for j in range(0,len(a),4))>0
    print(len(db),'compiles, edits by kind',Counter(z['test'] for z in edits))
    print('layouts by mode',Counter((q[1],len(list(regions(program(k)))),len(list(groups(program(k))))) for k,q in db.items()))
    full=program('exp');g,=groups(full);test=full[g[0].pc:g[-1].pc+10]
    assert len(test)==40
    for j in range(40):
        a=bytearray(test);a[j]^=128
        assert not list(groups(bytes(a)))
        assert not list(groups(test[:j]))
    assert not list(groups(b'\0'+test))
    for folder in ['corpus','operands']:
        files=sorted((base/'artifacts'/folder).glob('*.bin'))
        stats=Counter()
        for p in files:
            contents=p.read_bytes()
            stats['files']+=1;stats['regions']+=len(list(regions(contents)))
            stats['groups']+=len(list(groups(contents)))
        print(folder,stats)
        assert not stats["regions"]
if __name__=='__main__':check()
