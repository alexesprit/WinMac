"""Compile-only differential attribution to a matched original archive.
Never dispatch modified library files from this directory.
"""
from elementary import *
from pathlib import Path
import json
sys.path.insert(0,str(base.parent/'air/scripts'))
from passes import optimize
src=base.parent/'direct/artifacts/rt'
meta={z['hash']:z for z in csv.DictReader((base.parent/'direct/raw/rt/build.csv').open())}
work=d/'sites'
work.mkdir(exist_ok=True)
names={'exp2':0xa5,'log2':0xa4,'rsqrt':0xa3}
matcher=re.compile(r'^  %([\w.]+) = [^\n]*call [^@\n]*float @air\.fast_(exp2|log2|rsqrt)\.f32\(float [^)]+\)',re.M)
def load(h,path):
    if path=='msc':folder=base.parent/'rt/artifacts' if (base.parent/'rt/artifacts'/(h+'.metallib')).exists() else base.parent/'rt/artifacts/series'
    else:folder=src
    stem=folder/(h+('-rt' if path!='msc' else ''))
    text=Path(str(stem)+('-typed.original.ll' if path=='msc' else '-final.ll')).read_text()
    return text,Path(str(stem)+'.metallib').read_bytes(),Path(str(stem)+'.metallib.archive.bin').read_bytes()
def compile_one(folder,orig,txt,threads,key):
    p=folder/(key+'.metallib')
    gpu=p.with_suffix('.gpu')
    if not gpu.with_suffix('.bin').is_file():
        if folder.name.endswith('-direct'):
            from container_air import pack
            raw=sp.check_output(['metal-as','-','-o','-'],input=txt.encode())
            if raw[:4]==bytes.fromhex('dec0170b'):raw=raw[20:20+struct.unpack_from('<I',raw,12)[0]]
            body=pack(orig,raw)
        else:body,_=optimize(orig,'verify',txt)
        p.write_bytes(body)
        m={'compute_function':'main','max_total_threads_per_threadgroup':threads}
        desc=folder/'state.mtlp-json'
        desc.write_text(json.dumps({'pipelines':{'compute_pipelines':[m]}}))
        sp.run(['metal-nt','-platform_version','macos','26.6','27.0','-arch','applegpu_g17s','-N',desc,p,'-o',gpu],check=True)
        assert struct.unpack_from('<I',gpu.read_bytes(),8)[0]==355
        extract(gpu)
    return gpu.with_suffix('.bin').read_bytes()
def sites(h,path,selection):
    threads=math.prod(map(int,meta[h]['layout'].split('x')))
    raw,original,native=load(h,path)
    folder=work/(h+'-'+path);folder.mkdir(exist_ok=True)
    control=compile_one(folder,original,raw,threads,'baseline')
    print(h,path,'control match',control==native,len(control),len(native),flush=True)
    if control!=native:return
    choices=list(matcher.finditer(raw))
    print(Counter(m[2] for m in choices))
    report=folder/'sites.csv'
    done={row['name'] for row in csv.DictReader(report.open())} if report.exists() else set()
    stats=Counter()
    with report.open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow('name op target changes first last category context native variant'.split())
        for i,m in enumerate(choices):
            name,op=m[1],m[2]
            if selection and name not in selection:continue
            if name in done:continue
            target='exp2' if op=='log2' else 'log2'
            assert 'declare float @air.fast_'+target+'.f32' in raw
            txt=raw[:m.start(2)]+target+raw[m.end(2):]
            changed=compile_one(folder,original,txt,threads,name)
            dif=changes(native,changed)
            first=last=-1;category='length';region=''
            if len(changed)==len(native):
                if not dif:category='same'
                else:
                    first,last=dif[0][0],dif[-1][0];category='other'
                    if len(dif)==1:
                        j,b,e=dif[0]
                        if b==names[op] and e==names[target]:category='single'
                    region=native[first-6:first+4].hex()
            w.writerow([name,op,target,len(dif),first,last,category,region,digest(native),digest(changed)])
            stats[op,category]+=1
    print(stats,flush=True)
if __name__=='__main__':
    for prefix in sys.argv[1].split(','):
        h,=[z for z in meta if z.startswith(prefix)]
        for path in sys.argv[2].split(','):
            assert path in ('direct','msc')
            sites(h,path,set(sys.argv[3:]))
