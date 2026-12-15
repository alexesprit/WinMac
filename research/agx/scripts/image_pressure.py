"""Vary the number of independently live textures and guard every slot."""
from image_swap import *
alphabet='0123456789abcdefghijklmnopqrstuvwxyz'
def first():
    for n in [8,12,16,20,24,32]:
        for dim,abi in [('2','c'),('3','d'),('2','t')]:
            yield Test(dim+'f'+abi+'4'+str(n),'w',alphabet[:n],'0123'*(n//4),'xyz',True)
def fields(label,tests):
    with (r/(label+'-fields.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow('name n pc a b c d e f i j k l m n13 o p q r'.split())
        for t in tests:
            hits=list(matches(t.body()))
            for j,(k,x) in enumerate(hits):w.writerow([t.key(),j,k,*[f'{i:02x}' for i in x]])
            print(t.shape,len(hits),Counter((hex(x[9]),hex(x[10])) for p,x in hits))
if __name__=='__main__':
    measure('pressure',first(),sys.argv[1],2)
    fields('pressure',first())
