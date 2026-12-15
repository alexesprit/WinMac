"""Two scopes for shifted uint candidates. No linear consumption, no edits."""
from spills import *
import functools
from collections import Counter,defaultdict
def integer(buf):return int.from_bytes(buf,'little')
def word(s):return integer(bytes.fromhex(s))
def view(site):
    # Frozen calibration. The first tuple is the AND, second the OR XOR AND
    # of slot-stripped patterns before measuring held-out and retained bodies.
    base,var={'w':('230007002680a402','087a40f800700180'),
              'r':('248021002207ad02','107c400004000098')}[site]
    place=layout(site=='w',8)
    mask=sum(1<<x for x in place)
    minimum=word(base);wild=word(var)
    assert not (mask&wild or minimum&(mask|wild))
    return minimum,wild,mask
def verified(site):
    v=set()
    for size,a1,b1,t in list(plan('pilot'))+list(plan('round')):
        if site not in t or t=='dup':continue
        z=valid_map(body(size),site)
        for j in [a1,b1]:v.add(word(z[j][1]))
    if site=='r':
        assert v=={word('248021002607ad02')}
        v.add(word('248021002207ad02'))
    if site=='w':
        for count in (128,1024):
            v.add(integer(without(encode(0,True,count),True)))
    return v
def freeze():
    panels=[q for t in ['pressure','pressure-small'] for q in rows(n/(t+'.csv')) if q['key'].startswith('live-uint')]
    panels += [q for q in rows(n/'reuse-pilot.csv') if q['key'].startswith('read2-same')]
    assert len(panels)==56
    for site in 'wr':
        keys=[word(k) for row in panels for i,k,v in samples((m/(row['key']+'.bin')).read_bytes(),site)]
        base=functools.reduce(int.__and__,keys)
        var=functools.reduce(int.__or__,keys)^base
        assert (base,var)==view(site)[:2]
        print('train',site,len(keys),len(set(keys)),len(verified(site)))
@functools.lru_cache(None)
def matcher(site):
    base,var,mask=view(site)
    options=[]
    for i in range(8):
        fixed=(~(mask|var)>>(8*i))&255
        ch=[re.escape(bytes([c])) for c in range(256) if c&fixed==((base>>(8*i))&255)]
        options.append(b'['+b''.join(ch)+b']')
    return re.compile(b'(?='+b''.join(options)+b')'),verified(site)
def candidates(x,site):
    rx,narrow=matcher(site)
    base,var,mask=view(site)
    for hit in rx.finditer(x):
        pc=hit.start()
        if pc&1:continue
        span=x[pc:pc+8];v=integer(span)
        assert v&~(mask|var)==base
        yield pc,site,decode_slot(span,site=='w'),int(v&~mask in narrow),int(site=='r' and v&(1<<34)!=0)
def scan(x):
    return sorted(j for tag in 'wr' for j in candidates(x,tag))
def assess(x,frame):
    matches=scan(x)
    stats=[sum(q[1]==s for q in matches) for s in 'wr']
    strict=[sum(q[1]==s and q[3] for q in matches) for s in 'wr']
    nr=sum(q[4] for q in matches)
    over=sum(v*4>=frame for _,_,v,_,_ in matches)
    overlap=sum(j[0]<i[0]+8 for i,j in zip(matches,matches[1:]))
    stores={q[2] for q in matches if q[1]=='w'}
    read={q[2] for q in matches if q[1]=='r'}
    return [*stats,*strict,nr,len(stores&read),len(stores|read),over,overlap]
scan_header='writes reads tight_w tight_r flagged same_slots slots beyond intersect'
def row(label,key,path):
    info0=info(path);x=info0['main']
    v=decode(info0['__GPU_METADATA'])
    return [label,key,str(path.relative_to(root)),len(x),*v,*assess(x,v[3]),hashlib.sha256(x).hexdigest()]
def controls():
    for name in ['arrays-small','pressure-small','arrays','pressure','held','reuse-pilot']:
        for q in rows(n/(name+'.csv')):
            key=q['key']
            yield name,key,m/(key+'.obj')
    for folder in ['corpus','operands']:
        for p in sorted((a/folder).glob('*.obj')):
            if (p.with_suffix('.metal')).exists() and p.with_suffix('.bin').exists():yield folder,p.stem,p
def originals():
    for q in series:
        h=q['hash']
        yield q['family']+'-msc',h,file(h,'.metallib.archive.obj')
        yield q['family']+'-direct',h,root/'direct/artifacts/rt'/(h+'-rt.metallib.archive.obj')
def extra(mode):
    listed=n/'cohort.txt'
    if mode=='run' and not listed.exists():
        paths=[]
        for loc in ['msc','rt','air','direct','replay']:
            paths.extend(str(p.relative_to(root)) for p in (root/loc/'artifacts').rglob('*.metallib.archive.obj')
                         if not p.is_symlink() and p.with_suffix('.bin').exists())
        listed.write_text('\n'.join(sorted(paths))+'\n')
    for item in listed.read_text().splitlines():
        rel=Path(item)
        assert rel.parts[1]=='artifacts' and not rel.is_absolute() and '..' not in rel.parts
        yield rel.parts[0],rel.name[:-len('.metallib.archive.obj')],root/rel
def analyze(group,mode):
    freeze()
    data=[];seen=set()
    path=n/('scan-'+group+'.csv')
    for label,key,p in (controls() if group=='controls' else originals() if group=='originals' else extra(mode)):
        assert p not in seen;seen.add(p)
        try:z=row(label,key,p)
        except Exception:print('inspect',p,flush=True);raise
        data.append(z)
    save(path,'panel key object bytes '+cols+' '+scan_header+' hash',data,mode)
    panels=defaultdict(list)
    for q in rows(path):panels[q['panel']].append(q)
    for label,items in panels.items():
        def any_hits(q):return int(q['reads'])+int(q['writes'])>0
        print(label,len(items),Counter((int(q['f14'])>0,any_hits(q)) for q in items),
              'out of range/overlap',[sum(int(q[key]) for q in items) for key in ['beyond','intersect']],flush=True)
if __name__=='__main__':analyze(*sys.argv[1:])
