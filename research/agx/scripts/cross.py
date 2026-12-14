"""Compare identical AIR across offline targets and the local runtime's archive."""
from corpus import *
import csv
D=Path(sp.check_output(['xcrun','-f','metal-as'],text=True).strip()).parent
out=a/'cross';out.mkdir(exist_ok=True)
hs=lambda b:hashlib.sha256(b).hexdigest()
def compile_one(name,lib,entry,runtime,threads=None):
    script=out/(name+'.mtlp-json')
    desc={'compute_function':entry}
    if threads:desc['max_total_threads_per_threadgroup']=threads
    script.write_text(json.dumps({'pipelines':{'compute_pipelines':[desc]}}))
    hashes=[]
    for arch,subtype in [('g17g',339),('g17s',355)]:
        o=out/(name+'-'+arch+'.gpu')
        sp.run([D/'metal-nt','-platform_version','macos','26.6','27.0','-arch','applegpu_'+arch,'-N',script,lib,'-o',o],check=True)
        assert struct.unpack_from('<I',o.read_bytes(),8)[0]==subtype
        hashes.append(hs(extract(o)))
    w.writerow([name,hs(lib.read_bytes()),hs(runtime),*hashes,hashes[0]==hashes[1],hashes[1]==hs(runtime)])
    sys.stdout.flush()
w=csv.writer(sys.stdout)
w.writerow('name input runtime g17g g17s same_arch same_runtime'.split())
for n in cases:
    ar=(dest/(n+'.archive')).read_bytes()
    _,_,p,size,_=struct.unpack_from('>5I',ar,8)
    assert ar[p:p+4]==b'MTLB' and struct.unpack_from('<Q',ar,p+16)[0]==size
    lib=out/(n+'.metallib');lib.write_bytes(ar[p:p+size])
    compile_one(n,lib,'test',(dest/(n+'.bin')).read_bytes())
for n,threads in [('current',256),('A-hair',64),('current-select',256),('A-hair-color',64)]+[(p.stem,32) for p in sorted((base.parent/'rt/artifacts').glob('*.dxil'))]:
    lib=base.parent/('rt' if len(n)==16 else 'replay')/'artifacts'/(n+'.metallib')
    b=lib.read_bytes()
    entry=b[b.index(b'NAME')+6:].split(b'\0')[0].decode()
    compile_one(n,lib,entry,Path(str(lib)+'.archive.bin').read_bytes(),threads)
