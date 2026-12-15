"""Positive single-site controls, full synthetic screen, and a separate table-ABI census."""
from select_check import *
def synthetic():
    for name in ['corrected','indexed','blind']:
        for r in rows(logs/(name+'.csv')):
            order=json.loads(r['order'])
            yield r['key'],r['op'],order,[0]*len(order) if r['via']=='0' else None,False
    for r in rows(logs/'modes.csv'):
        yield r['key'],r['op'],list(range(4)),[0]*4 if r['via']=='0' else None,r['label']=='half'
    for r in rows(logs/'psos.csv'):
        yield r['key'],r['op'],list(range(4)),None,False
    for r in rows(logs/'contexts.csv'):
        yield r['key'],r['op'],[i^int(r['mask']) for i in range(16)],[0]*16,r['variant']=='half'
    for r in rows(logs/'textures.csv'):
        seq=json.loads(r['order'])
        yield r['key'],r['op'],[0]*len(seq),seq,False
    for op,label,images,states in jobs_joint():
        yield 'joint-'+op+'-'+label,op,states,images,False
    for op,n,d in wide_trials():
        yield f'wide-{op}-{n}-{d}',op,[0]*n,list(range(n))[::(-1 if d else 1)],False
    for n,label,order in high_jobs():
        yield f'high-{n}-{label}','sample',[0]*n,order,False
    for r in rows(logs/'position.csv'):
        if r['mode']=='slots':
            yield r['key'],r['op'],[i^int(r['mask']) for i in range(16)],[0]*16 if r['via']=='0' else None,False
    for r in rows(logs/'moved.csv')[::2]:
        yield r['new_key'],r['op'],[1,4,10,15],[0]*4 if r['via']=='0' else None,False
def synth(task):
    data=[];hits=[]
    for key,op,ss,ts,h in synthetic():
        z=info(key);b=z['main'];q=base_of(z)
        pos=q[48]//2
        live=sorted(set(ss));tset=sorted(set(ts or []))
        assert directory(z['__GPU_LD_MD'])[2]==sum(1<<v for v in live)
        want=Counter((op,live.index(s),tset.index(ts[j]) if ts else None,h) for j,s in enumerate(ss))
        found=[];public0=0
        for pc in range(0,len(b)-7,2):
            v=select_site(b,pc,pos,direct_texture=bool(ts),long_sample=len(tset)>16)
            if v is None:continue
            found.append((v.operation,v.sampler_rank,v.texture_rank,v.narrow))
            old=public(b,pc);public0+=int(old[0]=='m5_tex')
            hits.append([key,pc,b[pc:pc+9].hex(),pos,*found[-1],*old])
        data.append([key,op,pos,len(ss),len(live),len(tset),int(h),len(found),public0,int(want==Counter(found))])
        if want!=Counter(found):print('mixed',key,len(ss),len(found),want-Counter(found),Counter(found)-want)
    assert len(data)==len(set(r[0]for r in data))
    save(logs/'synthetic.csv','key op position uses samplers textures half hits public exact',data,task)
    save(logs/'synthetic-sites.csv','key pc window position op sampler texture half public bytes public_s public_t',hits,task)
    print('synthetic',len(data),sum(r[-1] for r in data),len(hits),sum(r[-2] for r in data),Counter((r[3]==1,r[-2]) for r in data))
def original(task):
    plan0=rows(root/'agx/raw/library/census/plan.csv')
    data=[]
    for row in plan0:
        z=pp.info(root/(row['path']+'.archive.obj'))
        b=z['main'];q=base_of(z)
        calls=[int(row[j]) for j in ('sample','compare','gather')]
        assert (47 in q)==bool(sum(calls)) and not (47 in q and 48 in q)
        pos=q.get(47,-2)//2
        # Different ABI from select_site. This is a candidate screen only.
        cand=Counter()
        if pos>=0:
            for j in range(0,len(b)-7,2):
                if b[j]&15==15 and (b[j+1]&252)==pos*2 and b[j+2]&15==2 and b[j+4]&0x62==0:
                    cand[b[j+1]&3]+=1
        counts=[cand[k] for k in range(4)]
        data.append([row['hash'],row['lib'],len(b),json.dumps(q,sort_keys=True),pos,*calls,*counts,
                     int(sum(calls)==sum(counts)),int(calls==counts[:3] and counts[3]==0)])
    save(logs/'corpus.csv','key lib bytes bases position sample compare gather op0 op1 op2 op3 total_match class_match',data,task)
    live=[r for r in data if r[4]>=0]
    print('corpus',len(data),Counter(x[4] for x in data),len(set(r[1] for r in live)),sum(r[-2] for r in live),
          sum(r[-1] for r in live),'no hit',[r[0] for r in live if not sum(r[8:12])])
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'synthetic':synth,'msc':original}[step](task)
