"""Test that changing the cell or the record actually reaches an observed output."""
from sibling_admit import *
def words(p):
    return struct.unpack('<32768I',p.read_bytes())
def count(d,e,slot):
    return sum(x!=y for x,y in zip(words(d/f'ref-{slot}.bin'),words(e/f'ref-{slot}.bin')))
def run(way):
    totals=Counter()
    with (logs/'sensitivity.csv').open('w',buffering=1) as fp:
        wri=csv.writer(fp)
        wri.writerow('hash early selected loads choice status mask_visits width_visits err290 err292'.split())
        for h in targets():
            for early in (0,1):
                base=cohort(h)+('early-' if early else '')
                d=folder(h,base+'u32',1,'stock')
                where=len(info[h][0])-1-early
                for choice in ['shared32','clear32','bright32']:
                    k=base+choice
                    code=(simulate if way=='run' else check)(h,k,1,'stock')
                    active=info[h][0][where] if where>=0 else None
                    row=[h,early,int(active is not None),active['loads'] if active else 0,choice,code]
                    if code==0:
                        e=folder(h,k,1,'stock')
                        cs=cells(e)
                        stats=records(e/'cpu.csv')
                        w=int(stats[int(info[h][1][0]['block'][1:])]['hits'])
                        g=[count(d,e,i) for i in (290,292)]
                        row.extend([sum(x[4] for x in cs),w,*g])
                        totals[early,bool(active),choice,*g]+=1
                    else:totals[early,bool(active),choice,'failed']+=1
                    wri.writerow(row)
    for k,v in sorted(totals.items(),key=str):print(k,v)
if __name__=='__main__':run(sys.argv[1])
