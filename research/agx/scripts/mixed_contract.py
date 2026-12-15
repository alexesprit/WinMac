"""Counter-control for the apparent contraction of ordinary half expressions."""
from mixed_fma import *
def test(execute):
    rows=list(triplets());obs=[reference(row) for row in rows]
    with (base/'raw/mixed-contract.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('case length sha errors different_fused'.split())
        for n,kind,order,op,body in variants():
            if op!='separate':continue
            name=n+'_off'
            src=out/(name+'.metal')
            code=template.replace('    float a=', '#pragma clang fp contract(off)\n    float a=').replace('// BODY',body)
            if execute:
                src.write_text(code)
                data=fixture(rows,kind,order)
                ar=out/(name+'.archive')
                got=sp.check_output([exe,src,'test','0',ar,'write'],input=data)
                (out/(name+'.out')).write_bytes(got)
                assert sp.check_output([exe,src,'test','0',ar,'load'],input=data)==got
                extract(ar)
            assert src.read_text()==code
            u=memoryview((out/(name+'.out')).read_bytes()).cast('I')
            assert len(u)==512 and all(v==0xcccccccc for i,v in enumerate(u) if i%8)
            diff=lambda k:sum(o[k]!=v for o,v in zip(obs,u[::8]))
            w.writerow([name,len(raw(name)),hashlib.sha256(raw(name)).hexdigest(),diff('separate'),diff('native')])
if __name__=='__main__':test('run' in sys.argv)
