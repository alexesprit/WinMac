"""Validate edge sets against predecessor annotations emitted by two independent printers."""
from traversal import *
def compare(text,air,h):
    g=Graph(text,air)
    pred={}
    for line in text.splitlines():
        if not (m:=label.match(line)):continue
        b='%'+(m[1] or m[2])
        pred[b]=set(names.findall(line.split('preds =')[-1])) if 'preds =' in line else set()
    undefined={v for vs in pred.values() for v in vs if v not in pred}
    assert len(undefined)<=1,(h,air,undefined)
    count=0
    for b,expected in pred.items():
        normalized=expected-undefined
        if expected&undefined:normalized.add('entry')
        assert normalized==g.pred[b],(h,air,b,normalized,g.pred[b])
        count+=len(normalized)
    assert not set(g.pred)-set(pred)
    return [h,'air' if air else 'dxil',len(pred),count,text.count('  switch ')]
if __name__=='__main__':
    with (r/'cfg-validation.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash ir labels edges switches'.split())
        for h in hot:
            for air,ext in [(True,'-typed.original.ll'),(False,'.dxil.dis')]:
                w.writerow(compare(file(h,ext).read_text(),air,h))
