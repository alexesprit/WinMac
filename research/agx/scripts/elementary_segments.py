"""If a joint compile changes layout, isolate the contiguous source intervals.
This runs offline compiles for direct and PSO creation only for MSC.
"""
from elementary_codes import *
def unit(h,path,stage='build'):
    folder=work/(h+'-'+path)
    raw,original,native=load(h,path)
    choices=[m for m in matcher.finditer(raw) if m[2]!='rsqrt']
    dims=meta[h]['layout'].split('x')
    threads=math.prod(map(int,dims))
    def compile(key,txt):
        if path=='direct':
            if stage=='audit':return (folder/(key+'.bin')).read_bytes()
            return compile_one(folder,original,txt,threads,key)
        f=folder/(key+'.metallib')
        arc=Path(str(f)+'.archive')
        out=arc.with_suffix('.bin')
        if stage!='audit' and not out.is_file():
            folder.mkdir(exist_ok=True)
            if not f.exists():f.write_bytes(optimize(original,'verify',txt)[0])
            with (folder/(key+'.pso')).open('w') as log:
                sp.run([base.parent/'msc/artifacts/archive-panel',*dims,f],check=True,stdout=log,stderr=log)
            extract(arc)
        return out.read_bytes()
    assert compile('baseline',raw)==native
    return raw,native,choices,folder,compile
def segment(h,path,stage='build'):
    raw,native,choices,folder,compile=unit(h,path,stage)
    items=[]
    def split(lo,hi,key=None):
        key=key or f'seg-{lo}-{hi}'
        txt=edits(raw,choices,lambda i:lo<=i<=hi)
        v=compile(key,txt)
        dif=changes(native,v)
        clean=len(v)==len(native) and all(j%2==0 and {old,new}=={164,165} for j,old,new in dif)
        expected=Counter(names[m[2]] for m in choices[lo-1:hi])
        ok=clean and Counter(b for _,b,_ in dif)==expected
        items.append([lo,hi,hi-lo+1,len(v)-len(native),len(dif),int(clean),int(ok),digest(v),' '.join(m[1] for m in choices[lo-1:hi])])
        if not ok:
            print(path,items[-1][:7],flush=True)
            if lo<hi:
                mid=(lo+hi)//2
                split(lo,mid);split(mid+1,hi)
    split(1,len(choices),'code-all')
    if stage=='audit':assert list(csv.reader((folder/'segments.csv').open()))[1:]==[list(map(str,x)) for x in items]
    else:
        with (folder/'segments.csv').open('w') as output:
            w=csv.writer(output);w.writerow('first last calls length delta clean ok sha sites'.split());w.writerows(items)
if __name__=='__main__':
    h,=[z for z in meta if z.startswith(sys.argv[1])]
    for path in sys.argv[2].split(','):segment(h,path,sys.argv[3])
