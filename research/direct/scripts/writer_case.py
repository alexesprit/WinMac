"""Keep all stages of the writer experiments. No runtime or library substitutions."""
from writer_build import *
import os
lab = base.parents[1]
sys.path.insert(0,str(lab/'air/scripts'))
from container_air import unwrap
def compile_one(ident, mode, file, opt=2):
    case = ident+'-'+mode+str(opt)
    tool = (out / mode if mode != 'stock' else build / 'bin') / 'llc'
    folder = out / case
    folder.mkdir(exist_ok=True)
    source = folder/'input.bc'
    source.write_bytes(unwrap(file.read_bytes()) if file.suffix=='.metallib' else file.read_bytes())
    lib = folder/'output.metallib'
    bc = folder/'output.bc'
    stages = []
    def run(args, **kw):
        print(shlex.join([str(a) for a in args]),file=f, flush=True)
        z = subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,**kw)
        stages.append(z.returncode)
        return z.returncode == 0
    with (raw/(case+'.log')).open('w') as f:
        print('input',file,sha(file),'llc',sha(tool),file=f)
        if run([tool,'-march=air','-O'+str(opt),'-filetype=obj',source,'-o',lib],
               env=dict(os.environ, METAL_DUMP_PREWRITE=str(folder/'pre.ll'))):
            bc.write_bytes(unwrap(lib.read_bytes()))
            run(['/opt/homebrew/opt/llvm/bin/llvm-dis',bc,'-o',folder/'opaque.ll'])
            if run(['metal-opt','-S',bc,'-o',folder/'typed.ll']):
                run(['metal-opt','-passes=verify','-disable-output',bc])
            print('library',sha(lib),file=f)
        print('stages',stages,file=f)
    print(case,stages)
    return stages

if __name__=='__main__':
    tag, mode, path, *opt = sys.argv[1:]
    compile_one(tag,mode,Path(path),int(opt[0]) if opt else 2)
