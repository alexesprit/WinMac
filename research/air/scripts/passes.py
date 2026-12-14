from container_air import *
import subprocess as sp,sys
# Preserve input sections and reflection while using Apple's typed bitcode reader/writer.
def optimize(b,passes,ll=None):
    d=Path(sp.check_output(['xcrun','-f','metal-as'],text=True).strip()).parent
    inp=unwrap(b) if ll is None else ll.encode()
    cmd=[d/'metal-opt','-passes='+passes,'-o','-','-']
    result=sp.check_output(cmd,input=inp)
    if result[:4]==bytes.fromhex('dec0170b'):result=result[20:20+struct.unpack_from('<I',result,12)[0]]
    text=sp.check_output([d/'metal-opt','-S','-o','-','-'],input=result).decode()
    return pack(b,result),text
def write(src,dst,passes,ll=None):
    b=Path(src+'.metallib').read_bytes()
    data,text=optimize(b,passes,ll)
    Path(dst+'.metallib').write_bytes(data)
    Path(dst+'.ll').write_text(text)
    print(dst,passes,len(b),len(data),len(text.splitlines()),*[text.count(x) for x in ['@air.wg.barrier(','@air.simd_ballot',' = load ',' = fptrunc ']])
if __name__=='__main__':write(*sys.argv[1:])
