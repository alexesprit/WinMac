from cv_view import view
from conversions import *
from collections import Counter
def inspect():
    with (base/'raw/cv-predictions.csv').open('w') as f:
        w=csv.writer(f);w.writerow('name status slot flags offset width'.split())
        for more in [False,True]:
            stats=Counter()
            for name,_,fn in probes(more):
                results=view(raw(name))
                live=name[2]=='s'
                slot=int(name[4])+1 if live else int(name[3]=='n')
                if len(results)!=1:
                    reason='none' if not results else 'multiple'
                    stats[reason]+=1
                    w.writerow([name,reason,-1,-1,-1,-1])
                    continue
                v=results[0]
                ok=(v.operation,v.flags,v.slot,v.saved)==(name[3],int(name[5]),slot,live)
                status='ok' if ok else 'incorrect'
                stats[status]+=1;w.writerow([name,status,v.slot,v.flags,v.index,v.width])
                for k in ['cast0','cast1']:
                    assert outputs(fn,datasets[k])==(out/(name+'.'+k+'.out')).read_bytes()
            print('displaced' if more else 'training',dict(stats))
    with (base/'raw/cv-scan.csv').open('w') as f:
        w=csv.writer(f);w.writerow('path bytes matches views'.split())
        for p in sorted(list((a/'corpus').glob('*.bin'))+list(out.glob('*.bin'))+list((base.parent/'replay/artifacts').glob('*.metallib.archive.bin'))):
            if p.parent==out and p.name.startswith('cv'):continue
            body=p.read_bytes();hits=view(body)
            w.writerow([p.relative_to(base.parent),len(body),len(hits),' '.join(f'{v.index}/{v.width}/{v.operation}' for v in hits)])
if __name__=='__main__':inspect()
