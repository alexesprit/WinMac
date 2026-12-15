"""Verify the synthetic controls without GPU access or modifying archived images."""
from cv_view import view
from cv_vector import cases_vec,answer
from conversions import *
from cv_vec_swap import candidates
from collections import Counter
import mixed_fma,mixed_pairs,mixed_contract,cv_edge
def rows(k):return list(csv.DictReader((base/'raw'/(k+'.csv')).open()))
def digest(b):return hashlib.sha256(b).hexdigest()
def cast():
    table=rows('cv-corpus')+rows('cv-held-corpus')
    truth={k:fn for more in [False,True] for k,_,fn in probes(more)}
    assert len(truth)==len(table)==192
    for info in table:
        k=info['name']
        b=raw(k)
        assert digest(b)==info['hash']
        v,=view(b)
        assert (v.operation,v.flags,v.slot,v.saved)==(k[3],int(k[5]),int(k[4])+1 if k[2]=='s' else int(k[3]=='n'),k[2]=='s')
        for key in ['cast0','cast1']:
            ref=outputs(truth[k],datasets[key])
            assert ref==(out/(k+'.'+key+'.out')).read_bytes() and digest(ref)==info[key]
    table={x['name']:x for x in rows('cv-vec')}
    assert len(table)==128
    for n,_,j,fn in cases_vec():
        assert digest(raw(n))==table[n]['main']
        region,=candidates(raw(n))
        assert region[2]==j
        for key in ['cast0','cast1']:
            ref=outputs(answer(key,j,fn),datasets[key])
            assert ref==(out/(n+'.'+key+'.out')).read_bytes() and digest(ref)==table[n][key]
    for tag,x,y,field,limit in [('cv-edits','before','after','output_sha',57),('cv-vec-edits','source','donor','sha',96)]:
        n=0
        for row in rows(tag):
            l,r=row[x],row[y]
            if l==r:continue
            target=out/(l+'-to-'+r)
            arc=(out/(l+'.archive')).read_bytes()
            assert len(raw(l))==len(raw(r)) and arc.count(raw(l))==1 and arc.replace(raw(l),raw(r))==target.with_suffix('.archive').read_bytes()
            result=target.with_suffix('.out').read_bytes()
            assert digest(result)==row[field]
            assert result in [(out/(r+'.'+data+'.out')).read_bytes() for data in ['cast0','cast1']]
            n+=1
        assert n==limit
        print(tag,n)
    cv_edge.run(False)
    edges=rows('cv-edge')
    assert len(edges)==64 and sum(int(t['numeric']) for t in edges)==4800
    for t in edges:
        assert int(t['numeric_bad'])==0
        assert t['nan_bits'].split('=')[0]==('7e00' if t['op']=='n' else '7fc00000')
    print('192 scalar, 128 vector, 64 exceptional controls')
def mixed():
    mixed_fma.run(False);mixed_contract.test(False);mixed_pairs.run(False)
    pairs=rows('mixed-pairs')
    assert len(pairs)==48 and sum(t['executed']=='True' for t in pairs)==10
    forms=rows('mixed-fma')
    assert len(forms)==54
    for t in forms:
        if t['op']=='separate':
            assert int(t['errors'])==64 and raw(t['name'])==raw(t['name'].replace('separate','native'))
        else:
            assert not int(t['errors'])
            assert t['different_from_alternate']==('' if t['op']=='float' else '64')
    off=rows('mixed-contract')
    assert len(off)==9
    for t in off:
        assert t['errors']=='0' and t['different_fused']=='64'
        assert len(raw(t['case']))==len(raw(t['case'][:-4]))+4
    print('54 expression variants, 9 contraction controls, 48 pairs')
if __name__=='__main__':
    cast();mixed()
