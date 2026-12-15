"""Do not dispatch the corpus. Reuse prior inputs and original proof hashes."""
from loop_tile import *
dest=d/'census';raw=r/'census';table=r/'census.csv'
for folder in (dest,raw):folder.mkdir(exist_ok=True)
def run():
    prior=list(csv.DictReader((base.r/'lds-census.csv').open()))
    assert len(prior)==len(set(q['hash'] for q in prior))==770
    done={row['hash'] for row in csv.DictReader(table.open())} if table.exists() else set()
    tmp=dest/'tmp.dxil'
    with table.open('a',buffering=1) as stream:
        out=csv.writer(stream)
        if not stream.tell():out.writerow('hash touch changed called hits selections before after'.split())
        for row in prior:
            h=row['hash']
            if h in done:continue
            msg=emit(h,tmp,True)
            (raw/(h+'.txt')).write_text(msg)
            calls=len(re.findall('^written ',msg,re.M))
            hits=re.findall(r'^tile (.*)$',msg,re.M)
            before=row['sha'];after=sha(tmp)
            if before!=after:
                assert hits
                shutil.copyfile(tmp,dest/(h+'-on.dxil'))
                emit(h,tmp,False)
                assert before==sha(tmp)
                shutil.copyfile(tmp,dest/(h+'-off.dxil'))
            out.writerow([h,row['touch'],int(before!=after),calls,len(hits),len(set(hits)),before,after])
def audit():
    prior=list(csv.DictReader((base.r/'lds-census.csv').open()))
    rows=list(csv.DictReader(table.open()))
    assert len(rows)==len(prior)==770
    for a,q in zip(prior,rows):
        h=q['hash'];msg=(raw/(h+'.txt')).read_text()
        assert h==a['hash'] and a['sha']==q['before']
        hits=re.findall(r'^tile (.*)$',msg,re.M)
        assert str(len(hits))==q['hits'] and str(len(set(hits)))==q['selections']
        assert str(len(re.findall('^written ',msg,re.M)))==q['called']
        assert int(q['changed'])==int(q['before']!=q['after'])
        if int(q['changed']):
            assert hits and q['before']==sha(dest/(h+'-off.dxil')) and q['after']==sha(dest/(h+'-on.dxil'))
            print(h,hits[-1])
    print('changes, distinct selections',collections.Counter((q['changed'],q['selections']) for q in rows))
if __name__=='__main__':
    if sys.argv[1]=='run':run()
    audit()
