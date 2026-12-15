"""Same live graph, direct top-level sampler arguments. For the private PR71 host only."""
import tempfile,csv,shutil
from types import FunctionType
import light_air
from light_sampler import *
programs={'hair':'light-hair-0','two':'light-hair-2','nohair':'light-nohair-0'}
work0=root/'direct/artifacts/slots'
raw0=root/'direct/raw/slots'
staging=root/'air/artifacts/slots'
for f in [work0,raw0]:f.mkdir(exist_ok=True)
class Slots(Samplers):
    def render(self):
        args=', '.join(f'{SAMPLER} %static{j}' for j in range(4))
        need(self.entry.count(') {')==1)
        self.entry=self.entry.replace(') {',', '+args+') {')
        # Keep Samplers.annotate and .val to prove and alias the four bindings.
        # Bypass the loading of a table through the root argument.
        text=Light.render(self)
        need(set(self.alias.values())=={0,1,2,3},'all sampler slots live')
        need(text.count('i32, i32)* @main')==text.count('!8, !10}')==1,'ABI mismatch')
        text=text.replace('i32, i32)* @main','i32, i32'+(', '+SAMPLER)*4+')* @main')
        text=text.replace('!8, !10}', '!8, !10, !11, !12, !13, !14}')
        for j in range(4):
            text+=f'!{11+j} = !{{i32 {5+j}, !"air.sampler", !"air.location_index", i32 {j}, i32 1, !"air.arg_type_name", !"sampler", !"air.arg_name", !"static{j}"}}\n'
        return text
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def retain(task,source,target):
    if task=='run' and not target.exists():shutil.copyfile(source,target)
    assert source.read_bytes()==target.read_bytes(),target
def generate(task,variants,group='direct'):
    output=[]
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        t=Path(tmp)
        emit=FunctionType(compile_air.__code__,dict(vars(light_air),d=t,libs=t))
        for key,stem in programs.items():
            file=d/(stem+'.ssa')
            shutil.copyfile(file,t/file.name)
            ref=libs/(stem+'.metallib')
            for mode,backend in variants:
                emit(stem,'',True,backend)
                label=key+'-'+mode
                for suffix in ('.ll','-final.ll','.metallib'):
                    retain(task,t/(stem+suffix),work0/(label+suffix))
                out=work0/(label+'.metallib')
                if mode=='direct':assert digest(out)==digest(ref),(key,digest(out),digest(ref))
                retain(task,out,staging/out.name)
                final=work0/(label+'-final.ll')
                txt=final.read_text()
                loads=txt.count(' = load '+SAMPLER+',')
                slots=txt.count('!"air.sampler"')
                if backend==Slots:assert not loads and slots==4
                output.append([key,mode,digest(file),digest(ref),digest(out),digest(final),loads,slots,txt.count('call void @air.wg.barrier')])
    file=raw0/('emit.csv' if group=='direct' else group+'.csv')
    if task=='run':
        with file.open('w') as f:
            w=csv.writer(f)
            w.writerow('program mode graph reference lib text loads slots barriers'.split())
            w.writerows(output)
    with file.open() as f:assert [list(map(str,r)) for r in output]==list(csv.reader(f))[1:]
    retain(task,file,root/'air/raw/slots'/(group+'.csv'))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    generate(task,[('direct',Light),('bound',Slots)])
