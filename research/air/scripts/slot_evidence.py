"""Join actual final replay sidecars to the separately generated strict controls."""
from slot_run import *
from slot_order import object_of
def compare(task,group,programs,variants):
    data=[]
    for key in programs:
        for arm in variants:
            tag=key+'-'+arm;src=library(tag)
            p=libs/src.name;arc=Path(str(p)+'.archive')
            assert sha(p)==sha(src)
            obs=lp.ac.u.native_path(p).with_suffix('.obj')
            if task=='run' and not obs.exists():
                sp.run([root/'agx/scripts/extract',arc],stdout=sp.DEVNULL,check=True)
            expected=object_of(key,arm);actual=lp.ac.u.info(obs)
            assert arc.read_bytes().count(actual['obj'])==1
            which=['main','prefix','relocs','__GPU_METADATA','__GPU_LD_MD','__GPU_STATS_MD','obj']
            flags=[int(actual[s]==expected[s]) for s in which]
            assert all(flags[:3])
            data.append([key,arm,sha(src),sha(arc),sha(obs),sha(actual['main']),*flags])
    write(log/(group+'-last.csv'),'program label lib archive obj main code prefix reloc md ld stats whole',data,task)
    print('last',Counter(tuple(r[6:]) for r in data))
def paired(task,pairs,tag):
    data=[]
    for direct,reverse,mode in pairs:
        for name,mask in [(direct,False),(reverse,True)]:
            for q in rows(log/(name+'-timings.csv')):
                program=q['first'].split('-')[0]
                a,b=float(q['a_us']),float(q['b_us'])
                ratio=float(q['paired_ratio'])
                if mask:a,b,ratio=b,a,1/ratio
                data.append([mode,program,q['case'],q['count'],int(mask),q['pixels'],a,b,100*(b/a-1),100*(ratio-1)])
    write(log/(tag+'-pairs.csv'),'binding program fixture count reversed pixels reference_us trial_us percent paired_percent',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    compare(task,'lighting',lighting,['msc','slots','static','list'])
    paired(task,[('first','second','slots'),('static-first','static-second','static'),('list-first','list-second','ordered-vs-slots')],'lighting')
