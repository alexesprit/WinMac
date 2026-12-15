"""Move the sampler-selector test to 08, 09, 0a, 0c, 0d and 0e."""
from select_position import *
def isolate_pos(task):
    data=[]
    for row in rows(logs/'position.csv'):
        if row['mode']!='slots' or row['mask']!='0' or row['access']=='none':continue
        op=row['op'];via=int(row['via']);access=row['access']
        exe=side_driver(task,op,via,'slots')
        key=row['key'];x=info(key);donor=key[:-1]+'15';y=info(donor)
        a=x['main'];b=y['main']
        assert {k for k in x if x[k]!=y[k]}=={'main','__TEXT','obj','__GPU_STATS_MD'}
        hits=json.loads(row['hits'])
        assert len(hits)==16
        assert [i for i,(r,t) in enumerate(zip(a,b,strict=True))if r!=t]==[j+5 for j,w in hits]
        for site,(j,w) in enumerate(hits):
            p=j+5
            assert a[j:j+8].hex()==w and a[p]&15==site and a[p]^b[p]==15
            assert a[j+1]==(12 if access=='write' else 8)+opcode[op]
            order=list(range(16));order[site]^=15
            ref=side_code(op,via,'slots',access,order)[1]
            tag=key+'-test'+str(site)
            r=swap(task,tag,key,'main',p,b[p:p+1],ref,exe)
            data.append([op,via,access,site,donor,j,w,*r])
        print('position',key,len(data),flush=True)
    save(logs/'position-edits.csv','op via access site donor pc window '+head,data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    isolate_pos(task)
