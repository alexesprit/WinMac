"""Include guards on empty and partial ownership, with uninstrumented controls."""
from ssa_holes import *
from ssa_device import sources
from typed_device import fields
def cpu(way):
    path=out/'holes-host.csv'
    with path.open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name n bits union owned skip blocks unique290 h290 unique292 h292'.split())
        for k in holes:
            for own in (False,True):
                name=typed_mix.world(k,256,own)
                if way=='cpu' and not (save/name/'cpu.json').exists():
                    assert typed_mix.trial(name,parts(k),256,own)==0
            data=proof(k,256)
            print(k,*data[:7],flush=True);w.writerow(data)
def control(way):
    source={k:sources[k] for k in pool}
    native={r['kind']:r['native'] for r in csv.DictReader((out/'native.csv').open())}
    with (out/'holes-stock.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow(fields)
        for k in holes:
            t='zero-'+k
            if way=='run' and not (save/t).exists():
                with redirect_stdout(io.StringIO()):run7(t,k,256,pool=source,admission=proof)
            with redirect_stdout(io.StringIO()):rows=check7(t)
            assert [r[1] for r in rows]==list(source)
            assert all(r[12]==native[r[1]] for r in rows)
            print('plain',k,len(rows),flush=True)
            w.writerows(rows)
if __name__=='__main__':
    way=sys.argv[1];cpu(way)
    if way!='cpu':
        main(way,list(holes))
        control(way)
