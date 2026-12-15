"""Component predictor fitted on scalar probes, tested with live vector sources."""
from cv_vector import *
from collections import Counter
def candidates(b):
    # Limited empirical templates. Conversion to half with a modifier can
    # have a separate instruction downstream. Match only the leading region.
    for i in range(0,len(b)-11,2):
        p=b[i:i+12]
        if p[0] not in (0x29,0x39,0x2b,0x3b) or p[1]>3 or p[7] not in (18,26):continue
        if p[0]&2:
            if p[2:5]!=bytes.fromhex('06803a') or p[6]!=161 or p[8:10]!=b'\x00\x82':continue
            if p[5]&~72!=48 or p[1]&1:continue
            yield i,'modified',p[1]//2+(p[5]&64)//32,5,64
        else:
            if p[2]!=4 or p[8]!=128:continue
            if p[3]&~16==8 and p[4] in (34,42) and p[5:7]==bytes.fromhex('30a0') and p[9:]==bytes.fromhex('064200') and not p[1]&1:
                role='narrow'
            elif p[3]&~16==10 and p[4:7]==bytes.fromhex('2220a4') and p[9]&127==6 and p[10]==64 and p[11] in (0,4):
                role='high' if p[1]&1 else 'low'
            else:continue
            yield i,role,p[1]//2+(p[3]&16)//8,3,16
def run_vec(execute=False):
    stats=Counter()
    file=base/'raw'/('cv-vec-edits.csv' if execute else 'cv-vec-predictions.csv')
    with file.open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('source donor status offset region bytes_changed different sha'.split())
        for n,_,j,fn in cases_vec():
            x=n[:4]+'0'+n[5]
            dest=raw(n);hits=list(candidates(dest))
            expect='modified' if n[3] in 'nr' and n[5] in '12' else {'l':'low','u':'high'}.get(n[3],'narrow')
            if len(hits)!=1 or hits[0][1:3]!=(expect,j):
                w.writerow([x,n,'miss',-1,'',0,0,'']);stats['miss']+=1
                continue
            p,role,component,index,bits_mask=hits[0]
            pred=bytearray(raw(x))
            pred[p+1]=(pred[p+1]&~2)|((j&1)<<1)
            pred[p+index]=(pred[p+index]&~bits_mask)|((j>>1)*bits_mask)
            if pred!=dest:
                w.writerow([x,n,'other_bytes',p,role,0,0,'']);stats['other_bytes']+=1
                continue
            status='identity' if not j else 'predicted'
            delta=len(changes(raw(x),dest))
            k='cast'+str((j+int(n[5]))%2)
            old=(out/(x+'.'+k+'.out')).read_bytes()
            want=(out/(n+'.'+k+'.out')).read_bytes()
            different=sum(l!=r for l,r in zip(memoryview(old).cast('I'),memoryview(want).cast('I')))
            digest=hashlib.sha256(want).hexdigest()
            if execute and j:
                assert different and 0<delta<=2
                arc=(out/(x+'.archive')).read_bytes()
                src=raw(x)
                assert arc.count(src)==1 and len(src)==len(pred)
                path=out/(x+'-to-'+n+'.archive')
                path.write_bytes(arc.replace(src,pred))
                assert check(x,path,k,answer(k,j,fn),'load',path.with_suffix('.out'))==digest
                status='executed'
            w.writerow([x,n,status,p,role,delta,different,digest]);stats[status]+=1
    print(stats)
if __name__=='__main__':run_vec('run' in sys.argv)
