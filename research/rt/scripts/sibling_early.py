"""Map the record-zero control to the actual traversal site. No device calls."""
from sibling_case import *
def screen(mode):
    with (logs/'early.csv').open('w',buffering=1) as fp:
        wri=csv.writer(fp)
        wri.writerow('hash status candidates visits selected trace probes reads active blocks outputs'.split())
        for h in targets():
            k=cohort(h)+'early-u32'
            code=(simulate if mode=='run' else check)(h,k,1,'stock')
            row=[h,code,len(info[h][0])]
            if not code:
                d=folder(h,k,1,'stock')
                c=cells(d);bits=Counter(x[2] for x in c);visits=records(d/'cpu.csv')
                counts=[int(visits[int(z['header'][1:])]['hits']) for z in info[h][0]]
                active=sum(v[2]>0 for v in [list(map(int,z.split()[1:])) for z in (d/'cpu.log').read_text().splitlines() if z.startswith('dim ')])
                row.extend([' '.join(map(str,counts)),str(dict(bits)),c[0][3],c[0][4],info[h][0][0]['loads'],active,sum(int(z['hits'])>0 for z in visits),sha(d/'ref-292.bin')])
            wri.writerow(row)
            print(*row[:-1],str(row[-1])[:8],flush=True)
if __name__=='__main__':screen(sys.argv[1])
