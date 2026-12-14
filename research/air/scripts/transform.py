import sys,subprocess as sp,re
from container_air import *
src,dst,mode=sys.argv[1:]
b=Path(src).read_bytes()
bc=unwrap(b)
def save(ext,data):Path(dst+'.'+ext).write_bytes(data)
save('original.bc',bc)
modern=mode=='modern'
if modern:
    ll=sp.check_output(['/opt/homebrew/opt/llvm/bin/llvm-dis','-o','-','-'],input=bc).decode()
else:
    import llvmlite.binding as llvm
    ll=str(llvm.parse_bitcode(bc))
save('original.ll',ll.encode())
if mode=="fold":
    from fold import fold
    ll=fold(ll)
if mode=='scale':
    assert ll.count('6.553600e+04')==4
    ll=ll.replace('6.553600e+04','3.276800e+04')
if modern:
    result=sp.check_output(['/opt/homebrew/opt/llvm/bin/llvm-as','-o','-','-'],input=ll.encode())
else:
    m=llvm.parse_assembly(ll);m.verify()
    result=m.as_bitcode()
if result[:4]==bytes.fromhex("dec0170b"):result=result[20:20+struct.unpack_from("<I",result,12)[0]]
save('ll',ll.encode());save('bc',result)
save('metallib',pack(b,result))
print(mode,len(bc),len(result))
