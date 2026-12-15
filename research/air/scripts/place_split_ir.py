"""Apply identical outer pointer edits to the interval producers with their own toolchain."""
from place_ir import *
def assemble(t,arm):
    if arm=='msc':return apple(t,True)
    bc=subprocess.check_output(['metal-as','-','-o','-'],input=t.encode())
    if bc[:4]==bytes.fromhex('dec0170b'):
        o,n=struct.unpack_from('<II',bc,8)
        bc=bc[o:o+n]
    assert bc[:4]==b'BC\xc0\xde'
    return bc
def main(task,arm,src,dest):
    orig=Path(src).read_bytes()
    t=Path(src).with_suffix('.ll').read_text()
    readback=apple if arm=='msc' else direct
    canonical=readback(unwrap(orig),False)
    info={}
    for mode,slots in modes.items():
        p=Path(dest)/(arm+'-'+mode+'.metallib')
        s,counts=adapt(t,slots)
        assert adapt(s,slots,1,2)==(t,counts)
        assert s.count('!"ranges"') and s.count('!"air.read_write"')==1
        if task=='run' and not p.exists():
            p.write_bytes(pack(orig,assemble(s,arm)))
        if mode=='base':assert p.read_bytes()==orig
        bc=unwrap(p.read_bytes())
        assert p.read_bytes()==pack(orig,bc)
        assert readback(bc,False)==adapt(canonical,slots)[0]
        info[mode]=[counts,hashlib.sha256(s.encode()).hexdigest(),hashlib.sha256(bc).hexdigest()]
    print(json.dumps(info))
if __name__=='__main__':main(*sys.argv[1:])
