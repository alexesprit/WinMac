"""Does the serialized result itself carry the selected native object?"""
from library_path import *
import re,program_pairs
def inventory(task):
    common=inputs('audit');d=[];classes={}
    original=source_lib.read_bytes();start,n=struct.unpack_from('<QQ',original,72)
    air=original[start:start+n]
    for row in rows(raw/'pairs.csv'):
        if not row['archive']:continue
        key=row['id']
        p=folder/(key+'.archive');b=p.read_bytes()
        assert sha(p)==row['archive']
        first=next(s for s in row['explicit'].split() if s!='wrong')
        donor=common[first]
        selected=program_pairs.info(donor.with_suffix('.obj'))['obj']
        obj=program_pairs.info(p.with_suffix('.obj'))['obj']
        assert b.count(air)==2 and b.count(obj)==1 and selected==obj
        assert row['saved']==first.split('-')[1]
        spans=[(m.start(),struct.unpack_from('<Q',b,m.start()+16)[0]) for m in re.finditer(b'MTLB',b)]
        assert len(spans)==2
        prior=classes.setdefault(sha(p),(key,p,row['saved']))
        assert row['saved']==prior[2]
        d.append([key,row['file'],first,sha(donor),sha(p),digest(obj),row['saved'],prior[0],len(b),*spans[0],*spans[1]])
    assert len(d)==24
    save(raw/'resaved.csv','id library first donor archive obj result class size first_pos first_len second_pos second_len',d,task)
    print(len(d),'full object matches',len(classes),'distinct')
    return list(classes.values())
def reopen(task):
    classes=inventory(task)
    data=[]
    for key,p,saved in classes:
        for method in ['url','data']:
            for route in ['plain','explicit','own']:
                book={'flat':source_lib,key:p}
                base='flat' if route=='explicit' else key
                options=[base,method,'plain'] if route=='plain' else [base,method,'strict',key]
                r=invoke(task,book,'reopen',len(data),*options)
                assert r[6]==('rsum' if route=='plain' else saved)
                data.append([*r,route,key,saved])
    save(raw/'reopen.csv','id file method option explicit status output saved bytes log archive mode key native',data,task)
    print(Counter((r[-3],r[6]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    build('audit')
    reopen(task)
