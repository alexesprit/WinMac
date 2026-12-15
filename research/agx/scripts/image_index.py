"""Test 5..32 simultaneously bound destinations, including previously missed forms."""
from image_pressure import *
from image_view import stores

def new():
    for n,mask in [(5,1),(7,2),(9,4),(15,8),(17,8),(23,16),(29,24),(32,31)]:
        for dim,fmt in [('2','h'),('2','i'),('3','f'),('3','u')]:
            slots=alphabet[:n]
            colors=('0123'*8)[:n] if mask%4 else ''.join(str((k+(k>>(mask.bit_length()-1)))%4) for k in range(n))
            t=Test(dim+fmt+'t4'+str(n),'w',slots,colors,'xyz',True)
            choices=[alphabet[k^mask] if k^mask<n else alphabet[k] for k in range(n)]
            assert sorted(choices)==list(slots) and ''.join(choices)!=slots
            assert all(colors[k]!=colors[k^mask] for k in range(n) if k^mask<n)
            yield t,t._replace(textures=''.join(choices))

def redirect(x,y):
    full=text(x);main=bytearray(x.body())
    n=x.slots();changed=[]
    windows=list(stores(main))
    if len(windows)!=n or sorted(k.direct for k in windows if k.direct is not None)!=list(range(n)):return None,[]
    lut={int(i,36):int(j,36) for i,j in zip(x.textures,y.textures)}
    for k in windows:
        if lut[k.direct]==k.direct:continue
        changed.append(k)
        main[k.pc:k.pc+18]=k.redirect(lut[k.direct])
    return full[:-len(main)]+bytes(main),changed
def test(action):
    counts=Counter()
    with (r/'index-check.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('src donor expected found exact main changed leader82 leader3d fields archive count0 output0 count1 output1'.split())
        for x,y in new():
            guess,changed=redirect(x,y)
            exact=guess==text(y)
            main=guess is not None and guess.endswith(y.body())
            extra=sum(k.code[7]==130 for k in changed)
            leader=sum(k.code[0]&8!=0 for k in changed)
            offsets=sorted(set(i for k in changed for i,u,v in delta(k.code,y.body()[k.pc:k.pc+18])))
            row=[x.key(),y.key(),len(x.textures),len(list(stores(x.body()))),int(exact),int(main),len(changed),extra,leader,' '.join(map(str,offsets))]
            counts['pass' if exact else 'miss']+=1
            if exact:
                assert set(offsets)<={3,8,10}
                row+=patch(x,y,guess,'address',action=='run')
                counts.update(extended7=extra,extended0=leader,changed=len(changed))
            w.writerow(row)
    print(counts)
if __name__=='__main__':
    measure('index',itertools.chain.from_iterable(new()),sys.argv[1],2)
    test(sys.argv[1])
