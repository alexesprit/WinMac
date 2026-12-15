"""Observe inner membership and intersect all eight exit masks on an admitted route."""
from ssa_observe import *
from typed_balance import rules,verify_both,save,run7,check7,io,redirect_stdout
pool={tag+'-'+m:dest/(n+suff+'.metallib') for m,n in zip(choices,labels()) for tag,suff in [('msc',''),('direct','-rt')]}
keys=['triple','fan1','fan8','variable','max4','max8','max16','max24']
holes={'zero0':[0,1,2,4,8,16,32,64],'last1':[0]*7+[128],
       'halfzero':[7,0,56,0,448,0,3584,0],'skewzero':[0,0,1,0,7,0,65535,0],
       'allzero':[0]*8}
absent=set(holes)
holes.update({'present-'+k:v.copy() for k,v in holes.copy().items()})
rules.update(holes)
def entered(key):
    return sum(1<<i for i,v in enumerate(rules[key]*4) if v or key not in absent)
def admission(key,n):
    if key in holes:
        from ssa_holes import proof
        return proof(key,n)
    return verify_both(key,n)
def expected(k,local):
    # All bits of a lane occur in the first outer pass, followed by 7 empty passes.
    # Union iterates in increasing record number, local in increasing lane rank.
    masks=rules[k]*4
    assert all(0<=v<1<<24 for v in masks)
    if local:return [sum(1<<i for i,q in enumerate(masks) if q.bit_count()>=m.bit_count()) if m else 0 for m in masks]
    return [sum(1<<i for i,q in enumerate(masks) if q&(1<<(m.bit_length()-1))) if m else 0 for m in masks]
def decode(key,n,kind,p,ref):
    obs=[]
    for slot in [290,292]:
        orig=struct.unpack('<32768I',(ref/f'ref-{slot}.bin').read_bytes())
        data=struct.unpack('<32768I',Path(str(p)+f'-{slot}.bin').read_bytes())
        lane=[]
        for j in range(n*32):
            idx=(j%128)*128+j//128
            assert orig[idx]!=0xa3a3a3a3
            lane.append(data[idx]^orig[idx])
        assert sum(v!=0xa3a3a3a3 for v in data)==len(lane)
        obs.append(lane)
    a=expected(key,not kind.endswith('off'))
    bad=sum(x!=y for x,y in zip(a*n,obs[0]))
    bound=entered(key)
    drops=sum(x!=(bound if bound&(1<<(j%32)) else 0) for j,x in enumerate(obs[1]))
    return [bad,drops,*[len(set(v)) for v in obs],*[' '.join(f'{q:08x}' for q in v[:32]) for v in [a,*obs]]]
def run(key,way,n=256):
    t='participation-'+key
    verify=admission(key,n)
    ref=save/verify[0];d=save/t
    stats={int(z['block']):int(z['hits']) for z in csv.DictReader((ref/'cpu.csv').open())}
    assert all(stats[b]==n*32 for b in (1163,1186,1190,1355,1366,1369))
    taken=int(any(rules[key]))
    people=entered(key).bit_count()*n
    assert stats[1112]==stats[1161]==people
    assert stats[1123]==taken*people and stats[1159]==(8-taken)*people and stats[1160]==8*people
    if way=='run' and not d.exists():
        with redirect_stdout(io.StringIO()):run7(t,key,n,pool=pool,admission=admission,strict=False)
    with redirect_stdout(io.StringIO()):rows=check7(t,strict=False)
    assert [v[1] for v in rows]==list(pool)
    result=[]
    for j,row in enumerate(rows):
        kind=row[1]
        assert sha(d/(kind+'.metallib'))==sha(pool[kind])
        a=decode(key,n,kind,d/f'gpu-{j}',ref)
        print(key,kind,*a[:4],flush=True)
        result.append([key,kind,n,row[12],*a])
    return result
def main(way,subset):
    target=out/('participation'+('-holes' if subset==list(holes) else '-some' if subset else '')+'.csv')
    records=[]
    with target.open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('key kind groups native owner_errors exit_errors n_owner n_exit expected observed exits'.split())
        for key in subset or keys:
            batch=run(key,way)
            w.writerows(batch);records.extend(batch)
    assert all(x[4:6]==[0,0] for x in records)
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
