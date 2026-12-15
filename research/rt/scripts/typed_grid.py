"""Recheck the five-path grid, including unchanged guards and full buffers."""
from typed_device import *
def grids(go):
    result=[]
    for n,key in [(1,'one')]+[(256,k) for k in cases]:
        t='test-one' if n==1 else f'test-{key}-256'
        if go and not (save/t).exists():run7(t,key,n)
        assert admit(key,n)==json.loads((save/t/'run.json').read_text())['proof']
        with redirect_stdout(io.StringIO()):rows=check7(t)
        assert [x[1] for x in rows]==list(libraries)
        result.extend(rows)
    with (save/'gpu.csv').open('w') as f:
        w=csv.writer(f);w.writerow(fields[:14]);w.writerows(result)
    print(len(result),'matches',sum(2*q[3]*32 for q in result),'written words',len(set(q[12] for q in result)),'archived mains')
if __name__=='__main__':grids('run' in sys.argv)
