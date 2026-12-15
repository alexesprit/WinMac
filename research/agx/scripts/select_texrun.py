"""Intervene on the texture component only and check the full 2x64x18 image."""
from select_joint import *
def rank_pair(w):
    return (w[5]>>3&14)|(w[6]>>3&1),w[5]&15
def score(task):
    data=[]
    for op,label,images,states in jobs_joint():
        key='joint-'+op+'-'+label
        z=info(key)
        expected=[(sorted(set(images)).index(t),sorted(set(states)).index(u)) for t,u in zip(images,states)]
        actual=[rank_pair(bytes.fromhex(w)) for _,w,_ in detect_more(z['main'])]
        assert Counter(expected)==Counter(actual)
        data.append([key,int(expected==actual),json.dumps(expected),json.dumps(actual)])
    save(logs/'rank-pairs.csv','key ordered expected actual',data,task)
    print('joint',len(data),sum(x[1] for x in data))
def address(task):
    data=[]
    for op in ['sample','gather']:
        key='tex-'+op+'-dense16';x=info(key)
        hits=list(detect_more(x['main']))
        for mask in [1,2,4,8]:
            other='joint-'+op+'-xor'+str(mask);y=info(other)
            assert {k for k in x if x[k]!=y[k]}=={'obj','__GPU_STATS_MD','__TEXT','main'}
            diff=[i for i,(a,b) in enumerate(zip(x['main'],y['main'],strict=True)) if a!=b]
            assert len(diff)==16 and diff==[pc+(6 if mask==1 else 5) for pc,_,_ in hits]
            for site,p in enumerate(diff):
                a=x['main'][p];b=y['main'][p];assert a^b==mask<<3
                new=list(range(16));new[site]^=mask
                ref=shader_tex(op,new)[1]
                tag=other+'-site'+str(site)
                trial=swap(task,tag,key,'main',p,bytes([b]),ref,target)
                data.append([op,site,mask,other,a,b,*trial])
        print('address',op,len(data),flush=True)
    save(logs/'texbits.csv','op site rank_bit donor before after '+head,data,task)
def load_checks(task):
    data=[]
    orders={'tex-'+op+'-'+name:o for op,name,o in tex_cases()}
    for key,order in orders.items():
        assert textures(info(key)['__GPU_LD_MD'])==sum(1<<i for i in set(order))
    for op in ['sample','gather']:
        for u,v in [('slot0','slot64'),('slot0','slot63'),('slot64','slot127'),('dense4','upper'),('spread4','mix')]:
            for first,second in [(u,v),(v,u)]:
                key='tex-'+op+'-'+first;donor='tex-'+op+'-'+second
                x=info(key);y=info(donor)
                assert {k for k in x if x[k]!=y[k]}=={'obj','__GPU_STATS_MD','__GPU_LD_MD'}
                field='__GPU_LD_MD';b=x[field];d=y[field]
                diff=[i for i,(j,k) in enumerate(zip(b,d,strict=True)) if j!=k]
                assert set(diff)=={72,74} or (min(diff)>=160 and max(diff)<176)
                test=swap(task,key+'-load-'+second,key,field,min(diff),d[min(diff):max(diff)+1],shader_tex(op,orders[donor])[1],target)
                data.append([op,donor,textures(b),textures(d),json.dumps(diff),*test])
    save(logs/'texmask.csv','op donor before after offsets '+head,data,task)
    print('texture bindings',len(data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'score':score,'loader':load_checks,'rank':address}[step](task)
