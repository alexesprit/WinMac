"""Held-out, compile-only site evaluation. The observed target is a full
exp/log swap with an archive-matched unedited control. No modified dispatch.
"""
from elementary_codes import *
from elementary_scan import scan
from elementary_segments import unit
import traceback
train={'776d835da5ffa646','8bbcbda6008eaa37','9a6eb0b35e956927'}
header='hash path set family status air predicted actual_common misses extras log exp delta baseline altered lib'.split()
def one(h,path,stage,local=False):
    raw,orig,b=load(h,path)
    ops=[q for q in matcher.finditer(raw) if q[2]!='rsqrt']
    expected=dict(scan(b))
    data=[h,path,'fit' if h in train else 'held',meta[h]['family']]
    actual={};dif=[];variant=b''
    folder=work/(h+'-'+path);folder.mkdir(exist_ok=True)
    threads=math.prod(map(int,meta[h]['layout'].split('x')))
    def compile(key,txt):
        if stage=='audit':return (folder/(key+'.bin')).read_bytes()
        return compile_one(folder,orig,txt,threads,key)
    if local:
        def compile(key,txt):
            f=folder/(key+'.metallib');arc=Path(str(f)+'.archive')
            out=arc.with_suffix('.bin')
            if stage!='audit' and not out.exists():
                if not f.exists():compile_one(folder,orig,txt,threads,key)
                with (folder/(key+'.pso')).open('w') as log:
                    sp.run([base.parent/'msc/artifacts/archive-panel',*meta[h]['layout'].split('x'),f],check=True,stdout=log,stderr=log)
                extract(arc)
            return out.read_bytes()
    elif path=='msc' and h.startswith('9a6e'):
        raw,b,ops,folder,compile=unit(h,path,stage)
    if not ops:status='empty'
    elif compile('baseline',raw)!=b:status='baseline'
    else:
        variant=compile('code-all',edits(raw,ops,lambda j:True))
        dif=changes(b,variant)
        if len(b)!=len(variant):status='length'
        elif any(j%2 or {l,z}!={164,165} for j,l,z in dif):status='nonlocal'
        else:
            status='ok';actual={j:'log2' if l==164 else 'exp2' for j,l,z in dif}
            if h in train:
                ref={int(z['selector']):z['op'] for z in csv.DictReader((folder/'map.csv').open())}
                assert ref==actual
    extra=expected.items()-actual.items();miss=actual.items()-expected.items()
    if stage!='audit' and status=='ok':
        with (folder/'holdout.csv').open('w') as out:
            w=csv.writer(out);w.writerow('selector op predicted differential context'.split())
            for j,t in sorted(actual.items()|expected.items()):w.writerow([j,t,int(j in expected),int(j in actual),b[j-6:j+4].hex()])
    count=Counter(actual.values())
    return data+[status,len(ops),len(expected),len(actual)-len(miss),len(miss),len(extra),count['log2'],count['exp2'],len(variant)-len(b) if variant else '',digest(b),digest(variant),digest(orig)]
def panel(stage,key,seq,local=False):
    report=r/('panel-'+key+'.csv')
    done={(x['hash'],x['path']):x for x in csv.DictReader(report.open())} if report.exists() else {}
    with report.open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow(header)
        for j,(h,path) in enumerate(seq):
            if stage=='audit':
                assert [done[h,path][k] for k in header]==list(map(str,one(h,path,stage,local)))
            elif (h,path) not in done:
                row=one(h,path,stage,local);w.writerow(row)
                if j<6 or j%10==9 or row[4]!='ok':print(j+1,*row[:12],flush=True)
def selection(mode):
    seq=[(h,path) for h in meta for path in ['msc','direct']]
    if mode=='fit':return [(h,p) for h,p in seq if h in train]
    if mode=='held':return [(h,p) for h,p in seq if h not in train]
    if mode=='local':
        return [(z['hash'],z['path']) for z in csv.DictReader((r/'panel-held.csv').open()) if z['status']=='baseline']
    raise ValueError(mode)
if __name__=='__main__':
    mode,stage=sys.argv[1:3]
    panel(stage,mode,selection(mode),mode=='local')
