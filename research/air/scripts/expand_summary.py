"""Summarize pipeline pairs. Retain both build orders and visit controls per program."""
from expand_device import *
def records(task):
    data=[]
    for h in targets:
        for arm in routes:
            base=info(file(h,arm,'orig'))
            old_f0,old_f14=ac.u.identify(file(h,arm,'orig'))[2:4]
            orig_spans,w=candidates(base['main'])
            for mode in ['once','quad']:
                new=info(file(h,arm,mode))
                frames=spans(new['main']);assert len(orig_spans)==len(frames)
                f0,f14=ac.u.identify(file(h,arm,mode))[2:4]
                material={k for k in base if base[k]!=new[k]}-{'obj','__GPU_STATS_MD'}
                delta=len(new['main'])-len(base['main'])
                local=sum((frames[k][1]-frames[k][0])-(orig_spans[k][1]-orig_spans[k][0]) for k in w)
                if mode=='quad':assert not material
                data.append([h,arm,mode,old_f0,old_f14,f0-old_f0,f14-old_f14,delta,local,delta-local,json.dumps(sorted(material))])
    save(log/'difference.csv','hash arm mode f0 f14 delta0 delta14 total localized remainder changes',data,task)
    sample=[x for x in data if x[2]=='once']
    print('byte deltas',[(min(q[i] for q in sample),median(q[i] for q in sample),max(q[i] for q in sample)) for i in range(5,10)])
    print('metadata',Counter(('__GPU_METADATA' in x[-1],'relocs' in x[-1]) for x in sample))
def effects(task,selections):
    data=[];stats=[]
    for mode,case in selections:
        p=log/mode/f'{case}-pairs.csv'
        pairs=rows(p)
        for key in ['stock','prefix','guard','guard-hint','combined']:
            z=[q for q in pairs if q['contrast']==key]
            assert len(z)==40
            values=[];ratios=[];pos=neg=0
            for h in targets:
                a,b=sorted([v for v in z if v['hash']==h],key=lambda v:v['order'])
                assert (a['order'],b['order'])==('a','b')
                c,d=[float(k['change']) for k in [a,b]]
                neg+=int(max(c,d)<0);pos+=int(min(c,d)>0)
                values.extend([c,d]);ratios.extend([float(k['ratio']) for k in [a,b]])
                data.append([mode,case,key,h,c,d,round((c+d)/2,6),a['src_us'],a['dst_us'],b['src_us'],b['dst_us']])
            r=lambda v:round(v,4)
            stats.append([mode,case,key,r(median(values)),r(median(ratios)),neg,pos,sum(u<0 for u in values),
                          r(median(map(abs,values))),r(median(values[::2])),r(median(values[1::2])),min(values),max(values)])
            print(*stats[-1][:10],flush=True)
    save(log/'programs.csv','mode case key hash a b average a_us b_us rev_a_us rev_b_us',data,task)
    save(log/'summary.csv','mode case key paired ratios both_faster both_slower wins absolute order_a order_b minimum maximum',stats,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for k in steps:
        if k=='native':records(task)
        elif k=='effects':effects(task,[('quad','lit.fade.4'),('once','lit.fade.4'),('once','lit-uneven'),('once','late-uneven')])
        else:raise ValueError(k)
