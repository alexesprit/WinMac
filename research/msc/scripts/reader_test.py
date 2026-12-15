"""Ablate MSC access annotation in the previously qualified replay."""
from readers import *
sys.path.insert(0,str(root/'air/scripts'))
from shape_sync import call,text,write,run,diag,audit
def build():
    for h in range(3):
        s=text(h,'rf')
        writer,={m[2] for m in call.finditer(s) if m[1]=='write'}
        def change(m):
            if m[1]=='read' and m[2]!=writer:
                assert m[0].endswith(', i32 3)\n')
                return m[0][:-3]+'0)\n'
            return m[0]
        candidate=call.sub(change,s)
        assert candidate!=s
        write(str(work/f'h{h}-rf'),str(work/f'h{h}-rf0'),'verify',candidate)
        def count(src,mode):return sum(m[1]=='read' and m[0].endswith(f', i32 {mode})\n') for m in call.finditer(src))
        expected=56 if h==1 else 8
        assert count(candidate,0)==count(text(h,'srv'),0)==expected
        assert count(candidate,3)==count(text(h,'srv'),3)==(16 if h==1 else 4)

def test(label):
    rev=label.endswith('rev')
    variants=['current','tagged','rf','rf0','srv','msl']
    dims=diag()+[(0,50,128,32,0),(1,115,32,3,0),(2,115,32,32,0)]
    if rev:dims.reverse()
    run(label,variants,dims,11,40,modes=(0,1,5),split=rev,reverse=rev,chains=(1,3))
    audit(label)
def check_native():
    with (r/'reader-main.csv').open('w') as f:
        w=csv.writer(f);w.writerow('h id bytes hash changes_vs_rf changes_vs_rf0'.split())
        for h in range(3):
            def load(k):return (work/f'h{h}-{k}.metallib.archive.bin').read_bytes()
            def distance(b,k):
                a=load(k)
                if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))
                return ''
            for k in ['tagged','rf','rf0','srv']:
                b=load(k)
                row=[h,k,len(b),hashlib.sha256(b).hexdigest(),distance(b,'rf'),distance(b,'rf0')]
                w.writerow(row)
                print(row[:3]+row[-2:])
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op=='native':check_native()
        elif op in ['srv','srv-rev']:test(op)
        else:raise ValueError(op)
