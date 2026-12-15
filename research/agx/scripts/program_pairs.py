"""Stronger equivalence test than a main hash. Archives only, no post-link claim."""
from image_swap import *
def cases():
    sys.path.insert(0,str(root/"rt/scripts"))
    from series import file
    rows=list(csv.DictReader((root/'air/raw/rtcv/native.csv').open()))
    for q in rows:
        h=q['hash'];m=q['mode']
        if m in ('orig','direct'):continue
        base=root/'air/artifacts/rtcv'
        dst=base/(h+'-'+m+'.metallib.archive.obj')
        orig=file(h,'.metallib.archive.obj')
        yield m,h,orig,dst
    for q in csv.DictReader((root/'msc/raw/lds-stage.csv').open()):
        h=q['hash']
        yield 'lds',h,*[root/'msc/artifacts/lds-panel'/(h+'-'+m+'.metallib.archive.obj') for m in ('off','on')]
def info(p):
    o=p.read_bytes()
    cpu,target,kind,sect=sections(o)
    assert (cpu,target,kind)==(GPU_CPU,355,1)
    rec={s:o[k:k+n] for (s,t),(k,n,z) in sect.items()}
    assert len(rec)==len(sect)
    body=p.with_suffix('.bin').read_bytes()
    assert rec['__TEXT'].endswith(body) and body
    rec['prefix']=rec['__TEXT'][:-len(body)]
    rec['main']=body
    rec['obj']=o
    # Collect relocation records and referenced external symbol names.
    n,=struct.unpack_from('<I',o,16);cmd=32;rel=None
    for _ in range(n):
        typ,size=struct.unpack_from('<II',o,cmd)
        if typ==25:
            for k in range(struct.unpack_from('<I',o,cmd+64)[0]):
                s=cmd+72+80*k
                if o[s:s+7]==b'__text\0':rel=struct.unpack_from('<II',o,s+56)
        if typ==2:table,nsyms,strings,sz=struct.unpack_from('<4I',o,cmd+8)
        cmd+=size
    start,nr=rel
    assert nr==sect['__TEXT','__text'][2]
    records=[]
    for i in range(nr):
        offset,value=struct.unpack_from('<II',o,start+8*i)
        assert offset<len(rec['__TEXT'])
        if value>>27&1:
            index=value&0xffffff
            assert index<nsyms
            pos,=struct.unpack_from('<I',o,table+index*16);assert pos<sz
            name=o[strings+pos:strings+sz].split(b'\0')[0]
        else:name=value&0xffffff
        records.append((offset,value>>24,name))
    rec['relocs']=tuple(records)
    return rec
def audit():
    groups=defaultdict(Counter)
    with (r/'text-pairs.csv').open('w',buffering=1) as out:
        w=csv.writer(out)
        keys=['main','prefix','__TEXT','relocs','__GPU_METADATA','__GPU_LD_MD','__GPU_ARCH_LD_MD','__GPU_STATS_MD','obj']
        w.writerow(['mode','hash','orig_prefix','new_prefix','orig_relocs','new_relocs']+keys+['orig_sha','new_sha'])
        for m,h,x,y in cases():
            u,v=info(x),info(y)
            same=[int(u[k]==v[k]) for k in keys]
            w.writerow([m,h,len(u['prefix']),len(v['prefix']),len(u['relocs']),len(v['relocs']),*same,sha(u['__TEXT']),sha(v['__TEXT'])])
            groups[m][tuple(same)]+=1
    for m,c in groups.items():print(m,sum(c.values()),c)
if __name__=='__main__':audit()
