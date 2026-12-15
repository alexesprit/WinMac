"""Check composition identity, stripping controls and timed evidence."""
from resolve_renumber import *
from container_air import unwrap
import hashlib
def verify():
    for stage in stages:
        for k in ('rename','delay','loads'):
            src=(ob/(stage+'-'+k+'.ll')).read_text()
            reread=(ob/(stage+'-n'+k+'.ll')).read_text()
            assert restore(src,stage)==reread
            if k=='rename':assert reread==code(stage)
    mask={}
    for k in ('plain','rename','nrename','ndelay','nloads'):
        b=unwrap((ob/('msc-'+k+'.metallib')).read_bytes())
        stripped=sp.check_output(['metal-opt','-passes=strip','-o','-','-'],input=b)
        mask[k]=len(b),len(stripped),hashlib.sha256(stripped).hexdigest()
    assert len({mask[k][-1] for k in ['plain','rename','nrename']})==1
    with (rr/'stripped.csv').open('w') as o:
        w=csv.writer(o);w.writerow('kind bytes stripped sha'.split())
        for k,v in mask.items():w.writerow([k,*v])
    rows=[]
    for m in (0,4):
        for stage in stages:
            for side in ('fwd','rev'):
                tag=f'number-{stage}-{m}-{side}'
                values=audit_delays(tag)
                assert all(z[-3]==0 for z in values.values())
                rows.append([tag,*[values[k][6] for k in ['original','nrename','ndelay','nloads']]])
    with (rr/'placement.csv').open('w') as o:
        w=csv.writer(o);w.writerow('tag orig noop chain loads'.split());w.writerows(rows)
if __name__=='__main__':verify()
