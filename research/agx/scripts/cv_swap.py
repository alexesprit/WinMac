"""Test each field on synthetic compiler-donor archives only."""
from cv_view import view
from conversions import *
from collections import Counter
def recipe(x,y):
    p,=view(raw(x));q,=view(raw(y))
    if p.index!=q.index or p.saved!=q.saved or p.width!=q.width:return
    if p.slot!=q.slot and p.operation==q.operation and p.flags==q.flags and p.saved:
        alt=p.operation in 'nr' and p.flags in (1,2)
        return 'operand',{1:2,5 if alt else 3:64 if alt else 16}
    if p.slot!=q.slot or int(x[4])!=int(y[4]):return
    if p.flags==q.flags and {p.operation,q.operation}=={'l','u'}:
        return 'low_high',{1:1}
    if p.operation!=q.operation:return
    if p.operation in 'lu':
        if p.flags^q.flags==1:return 'neg',{11:4}
        if p.flags^q.flags==2:return 'abs',{9:128}
    if p.operation in 'nr' and {p.flags,q.flags}=={1,2}:return 'neg_vs_abs',{5:8}
def run():
    names={n:f for n,_,f in probes()}
    count=Counter()
    with (base/'raw/cv-edits.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('before after class layout address changes data mismatches output_sha'.split())
        for x,y,diff in pairs(names):
            r=recipe(x,y)
            if not r:continue
            field,mask=r
            item=field,x[2],x[3]
            if count[item]>=5:continue
            source=raw(x);target=raw(y)
            v,=view(source);p=v.index
            pred=bytearray(source)
            for j,m in mask.items():pred[p+j]=(pred[p+j]&~m)|(target[p+j]&m)
            if pred!=target:continue
            k='cast'+str(count[item]%2)
            expected=(out/(y+'.'+k+'.out')).read_bytes()
            orig=(out/(x+'.'+k+'.out')).read_bytes()
            changed=sum(u!=v for u,v in zip(memoryview(expected).cast('I'),memoryview(orig).cast('I')))
            if not changed:continue
            assert changed<=64 and len(pred)==len(target)==len(source)
            arc=(out/(x+'.archive')).read_bytes()
            assert arc.count(source)==1
            path=out/(x+'-to-'+y+'.archive')
            path.write_bytes(arc.replace(source,pred))
            digest=check(x,path,k,names[y],'load',path.with_suffix('.out'))
            assert digest==hashlib.sha256(expected).hexdigest()
            word=' '.join(f'{i-p}:{l:02x}>{r:02x}' for i,l,r in diff)
            w.writerow([x,y,field,x[2],p,word,k,changed,digest])
            count[item]+=1
    print(sum(count.values()),'substitutions',dict(count))
if __name__=='__main__':run()
