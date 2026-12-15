"""Freeze candidate bodies first. Every live substitution must equal the donor."""
from sign_controls import *
from sign_bits import predict
def prepare(label):
    rows=[]
    for case in dataset(label):
        op,layout,j,off,mod=case
        original=op if layout=='full' else scalar(op,j,off)
        b=(d/(original+'.bin')).read_bytes()
        forecast=predict(b,*case)
        rows.append([name(*case),original,digest(b),digest(forecast) if forecast else 'excluded'])
    path=reports/(label+'-predictions.csv')
    if not path.exists():
        with path.open('w') as f:
            w=csv.writer(f);w.writerow('name original baseline prediction'.split());w.writerows(rows)
    assert [list(r.values()) for r in csv.DictReader(path.open())]==rows
    print(label,len(rows),sum(q[-1]!='excluded' for q in rows),digest(path.read_bytes()),flush=True)
    return rows
def trial(case,ref,stage):
    key,original,orig,forecast=ref
    assert key==name(*case)
    before=(d/(original+'.bin')).read_bytes()
    body=(folder/(key+'.bin')).read_bytes()
    assert orig==digest(before)
    modified=predict(before,*case)
    delta=len(body)-len(before)
    if modified is None:return ['excluded',delta,'','','']
    if body!=modified:return ['unmatched',delta,'','','']
    assert forecast==digest(body)
    if body==before:return ['unchanged',0,'','','']
    assert len(before)==len(modified)
    if stage=='plan':return ['predicted',0,'','','']
    arc=(d/(original+'.archive')).read_bytes()
    assert arc.count(before)==1
    expected=arc.replace(before,modified)
    copy=folder/(key+'-edit.archive')
    if stage=='run' and not copy.exists():copy.write_bytes(expected)
    assert copy.read_bytes()==expected
    hashes=[]
    for seed in (0,1):
        x,f=inputs(case,seed)
        result=folder/(key+f'-edit.{seed}.out')
        if stage=='run' and not result.exists():
            result.write_bytes(run(d/(original+'.metal'),copy,'load',x))
        actual=result.read_bytes()
        assert actual==(folder/f'{key}.{seed}.out').read_bytes()
        test(actual,seed,f);hashes.append(digest(actual))
    return ['verified',0,digest(expected),*hashes]
def edits(label,stage):
    rows=prepare(label)
    dest=reports/(label+('-plan.csv' if stage=='plan' else '-edits.csv'))
    saved={q['name']:q for q in csv.DictReader(dest.open())} if dest.exists() else {}
    count=Counter()
    with dest.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('name status delta archive result0 result1'.split())
        for c,r in zip(dataset(label),rows):
            info=trial(c,r,stage)
            if stage=='audit' or r[0] in saved:assert list(saved[r[0]].values())==[r[0],*map(str,info)]
            else:w.writerow([r[0],*info])
            count[info[0]]+=1
    print(count,flush=True)
if __name__=='__main__':
    for label in sys.argv[2:]:
        if sys.argv[1]=='prepare':prepare(label)
        else:edits(label,sys.argv[1])

