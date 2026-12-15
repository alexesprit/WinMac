"""Compare destination permutations with the same original set of tiles.
Use one fixed random sample of tiles and then vary their issue order only.
"""
from list_order import *
import random
targets=['ymajor','xmajor','morton','block']
rootdir=sortdir/'layouts';rawdir=sortlog/'layouts'
for p in (rootdir,rawdir):p.mkdir(exist_ok=True)
def priority(k,word):
    x=word&255;y=word>>8
    assert x<32 and y<32
    if k=='ymajor':return x+32*y
    if k=='xmajor':return y+32*x
    if k=='block':return x%4+4*(y%8)+32*(x//4)+256*(y//8)
    assert k=='morton'
    return sum((((y>>b)&1)+2*((x>>b)&1))<<(2*b) for b in range(5))
def fixed_set(n,group,seed):
    # Give every group size the same selected tiles, even for partial grids.
    all_words=list(permutation('msc'))
    rng=random.Random(seed)
    rng.shuffle(all_words)
    picked=sorted(all_words[:n])
    assert n%group==0 and len(picked)==n
    pieces=[picked[j:j+group] for j in range(0,n,group)]
    rng.shuffle(pieces)
    return tuple([v for row in pieces for v in row]+all_words[n:])
def layout_msl(k):
    # Encode all orders as a row no. and a bit for the original bitset rank.
    s=(root/'rt/src/list_order.metal').read_text()
    original='uint key=src[j],bit=1u<<(key&31),y=(key>>8)&31;'
    assert s.count(original)==2
    shift={
        'ymajor':'a+32*b',
        'xmajor':'b+32*a',
        'block':'(a%4)+4*(b%8)+32*(a/4)+256*(b/8)',
        'morton':'+'.join(f'((((b>>{j})&1)+2*((a>>{j})&1))<<{2*j})' for j in range(5))
    }[k]
    return '#define METHOD 0\n'+s.replace(original,f'''uint key=src[j],a=key&31,b=(key>>8)&31;
        uint cell={shift};
        uint bit=1u<<(cell&31),y=cell>>5;''')
def metal():
    for k in targets:
        src=samples/('order_'+k+'.metal');src.write_text(layout_msl(k))
        compile_msl(src,src.stem)
def target_host():
    text=order_host()
    text=model.replace(text,'@[@"rank",@"network",@"copy"]','@[@"ymajor",@"xmajor",@"morton",@"block"]')
    lo=text.index('        bool seen[1024]')
    hi=text.index('        memcpy(cb.contents',lo)
    text=text[:lo]+r'''        auto tape=[NSData dataWithContentsOfFile:[dest stringByAppendingPathComponent:@"source.bin"]];
        assert(tape.length==cb.length);
        memcpy(list,tape.bytes,cb.length);
        bool seen[1024]={};
        for(U i=0;i<1024;i++){
            U x=list[i]&255,y=list[i]>>8;assert(x<32 && y<32);
            assert(!seen[x+32*y]);seen[x+32*y]=true;
        }
'''+text[hi:]
    text=model.replace(text,'        if(![method isEqualToString:@"copy"])std::sort(expected.begin(),expected.end());',r'''        auto target=[NSData dataWithContentsOfFile:[dest stringByAppendingPathComponent:[method stringByAppendingString:@".ref"]]];
        if(replace){
            assert(target.length==4*groups);
            memcpy(expected.data(),target.bytes,target.length);
        }''')
    return text
def libraries(d,selected,seq,n):
    prepare(d,selected)
    (d/'source.bin').write_bytes(struct.pack('<1024I',*seq))
    for k in targets:
        assert (samples/('order_'+k+'.metal')).read_text()==layout_msl(k)
        shutil.copyfile(samples/('order_'+k+'.metallib'),d/(k+'.metallib'))
        order=sorted(seq[:n],key=lambda v:priority(k,v))
        (d/(k+'.ref')).write_bytes(struct.pack(f'<{n}I',*order))
def copy_source(h,k):
    if k.endswith('-voxel'):return stage(h,k)
    return lib(h,k.split('-')[0])
def lookup(seq):
    def keys(name):
        assert name=='input'
        return seq
    sub=using(subset,permutation=keys)
    return sub,using(surfaces,subset=sub,permutation=keys)
def locality(seq):
    # Number of distinct 4x8 blocks and rows touched by each batch of 16.
    coord=[(w%256,w//256) for w in seq]
    blocks=[];rows=[]
    for i in range(0,len(coord),16):
        part=coord[i:i+16]
        blocks.append(len({(x//4,y//8) for x,y in part}))
        rows.append(len({y for x,y in part}))
    return [statistics.mean(row) for row in (blocks,rows)]
def probe(h,mask,priv,route,n,group,seed,mode):
    tag=f'target-{h[:4]}-{mask}-{priv}-{route}-{n}-{group}-{seed}'
    seq=fixed_set(n,group,seed);sub,surface=lookup(seq)
    assert len(set(seq))==1024
    _,_,env,orig=sub(h,mask,n,'input')
    dense=route+'-slot-voxel';stock=['msc']+(['direct'] if route=='direct' else [])
    kinds=stock+[route+'-'+k for k in targets]+[dense]
    if group>1:kinds.reverse()
    exe=fa/f'layouts{priv}';rounds=14 if route=='direct' else 12
    if mode=='run' and not (fr/tag).exists():
        start=using(invoke,prepare=lambda d,k:libraries(d,k,seq,n))
        start(tag,h,'short',kinds,exe,model.fm/(h+'.slots'),n,1,rounds,priv,'input',copy_source,env)
    table,groups,vol,(d,rec,meta,t,first,post)=surface(tag,h,mask,mode)
    assert (meta['groups'],meta['sets'],meta['private'],meta['exe'],meta['kinds'],meta['trials'])==(n,1,priv,sha(exe),kinds,rounds)
    check_spans(d,dense,table,vol,'span6layers')
    assert (d/'source.bin').read_bytes()==struct.pack('<1024I',*seq)
    results=[]
    for k in kinds:
        p=d/(k+'.metallib');algo=k.split('-')[-1]
        assert sha(p)==sha(copy_source(h,k))
        archive=Path(str(p)+'.archive.bin')
        assert sha(archive)==sha(fa/'pso'/f'{h}-{k.split("-")[0]}-{int(k==dense)}.metallib.archive.bin')
        start=list(seq[:n]);order=start;helper='';short=[0];main=first[k]
        if algo in targets:
            order=sorted(start,key=lambda w:priority(algo,w))
            want=struct.pack(f'<{n}I',*order)
            assert (d/(algo+'.ref')).read_bytes()==want
            assert (d/(k+'.keys')).read_bytes()==b'\xa3'*256+want+b'\xa3'*(256+4096-4*n)
            assert sha(d/(algo+'.metallib'))==sha(samples/('order_'+algo+'.metallib'))
            helper=sha(d/(algo+'.metallib.archive.bin'))
            short=first[k];main=post[k]
        elif k==dense:helper=sha(postfile(d,k));short=post[k]
        results.append([tag,h,mask,priv,route,n,group,seed,k,*locality(start),*locality(order),med(t[k]),relative(t[k],t[route]),med(main),med(short),sha(archive),helper])
    print(tag,[(x[8],x[13],x[14]) for x in results],flush=True)
    return results
columns='tag hash mask private route groups chunk seed build source_blocks source_rows blocks rows us vs_stock main_us other_us native helper'
def run_targets(key,mode):
    h,mask,priv,route=key.split('-')
    h=next(x for x in family if x.startswith(h))
    assert (fa/'layouts.mm').read_text()==target_host()
    for k,original in zip(targets,['msc','msc-col','msc-morton','msc-block']):
        assert tuple(sorted(permutation('msc'),key=lambda w:priority(k,w)))==permutation(original)
    data=[];seed=20261215
    for n in [256,1024]:
        same={}
        for group in [1,16,n]:
            records=probe(h,int(mask),int(priv),route,n,group,seed,mode)
            d=fa/records[0][0];ref=fr/d.name
            cases=read(ref/'images.csv')
            for x in cases:
                assert same.setdefault(x['slot'],x['actual'])==x['actual']
            data.extend(records)
    store_table(rawdir/(key+'.csv'),columns,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':metal();compile_host('layouts',target_host())
    else:
        for item in sys.argv[2:]:run_targets(item,sys.argv[1])
