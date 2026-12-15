"""Compare a list-sized writer to the fixed physical grid."""
from sparse_tiles import *
from family_more import using
def aligned(n):return (n+3)//4
def compact_bytes(n):return (size+aligned(n)*384)*16
def tile_host():
    s=custom_host()
    s=model.replace(s,'        if([name isEqualToString:@"voxel"])',r'''        if([name isEqualToString:@"compact"]){postPath=[dest stringByAppendingPathComponent:@"post-compact.metallib"];height=68;}
        if([name isEqualToString:@"voxel"])''')
    s=model.replace(s,'    constexpr U nbytes=772096,guard=256;',r'''    constexpr U guard=256;
    const U pages=(groups+3)/4,extent=(8192+pages*384)*16;''')
    s=model.replace(s,'newBufferWithLength:nbytes+2*guard','newBufferWithLength:772096+2*guard')
    s=model.replace(s,'newBufferWithLength:rows.length','newBufferWithLength:extent+2*guard')
    s=model.replace(s,'bool partial=[build containsString:@"-head-"];',r'''bool partial=[build hasSuffix:@"-compact"];
        const U nbytes=partial?extent:772096;''')
    s=model.replace(s,'bytes=partial?3712*16:nbytes','bytes=partial?32*16*pages:nbytes')
    return model.replace(s,'MTLSizeMake(116,heights[i],1)','MTLSizeMake(partial?pages:116,heights[i],1)')
def bind(h,k):
    if k.endswith('-compact'):return compact(h,k.split('-')[0],'audit')
    return stage(h,k)
def setup(dest,kinds):
    prepare(dest,kinds)
    shutil.copyfile(samples/'compact.metallib',dest/'post-compact.metallib')
def records(table,groups,n,dense):
    want=bytearray([0xb7])*compact_bytes(n)
    extent=aligned(n)*32*16;want[:extent]=bytes(extent)
    indices=set()
    for (x,y),events in table.items():
        k=layout_index(groups[x,y],x,y);i=y*86+x
        assert k not in indices and 0<=k<8*n
        indices.add(k)
        head,*tail=struct.unpack_from('<4I',dense,16*i)
        assert head==len(events)<7 and tail==[0,0,0]
        word=head|(x<<4)|(y<<17)
        assert ((word>>4)&8191,(word>>17)&8191)==(x,y)
        struct.pack_into('<I',want,16*k,word)
        for j in range(head*2):
            p=16*(i+stride*(1+j))
            q=16*(size+k//32*384+j*32+k%32)
            assert q+16<=len(want)
            want[q:q+16]=dense[p:p+16]
    return want
def run_case(h,mask,n,name,priv,route,mode):
    key='msc' if name=='row' else 'msc-'+name
    tag=f'tile-{h[:4]}-{mask}-{n}-{name}-{priv}-{route}'
    dense=route+'-slot-voxel';tiles=route+'-compact'
    kinds=['msc']+(['direct'] if route=='direct' else [])+[dense,tiles]
    if name!='row':kinds.reverse()
    exe=fa/f'tiles{priv}';sets=1;trials=12
    _,_,env,_=subset(h,mask,n,key)
    if mode=='run' and not (fr/tag).exists():
        using(invoke,prepare=setup)(tag,h,'short',kinds,exe,model.fm/(h+'.slots'),n,sets,trials,priv,key,bind,env)
    table,groups,vol,(d,rec,meta,t,first,post)=surfaces(tag,h,mask,mode)
    assert (meta['exe'],meta['groups'],meta['private'],meta['sets'],meta['trials'],meta['kinds'],meta['env']['STUDY_LIST'])==(sha(exe),n,priv,sets,trials,kinds,key)
    native=[]
    for k in kinds:
        p=d/(k+'.metallib')
        assert sha(p)==sha(bind(h,k))
        body=Path(str(p)+'.archive.bin')
        if k!=tiles:assert sha(body)==sha(fa/'pso'/f'{h}-{k.split("-")[0]}-{int(k==dense)}.metallib.archive.bin')
        writer=d/('post-compact.metallib' if k==tiles else 'post-voxel.metallib')
        assert sha(writer)==sha(samples/writer.name[5:])
        native.append([k,sha(body),body.stat().st_size,sha(Path(str(writer)+'.archive.bin')) if '-' in k else ''])
    store_table(rec/'native.csv','kind native bytes writer',native,mode)
    sent,vox,_=check_spans(d,dense,table,vol,'span6layers')
    assert vox==68*len(table)
    target=records(table,groups,n,(d/(dense+'.records')).read_bytes())
    actual=(d/(tiles+'.records')).read_bytes()
    if actual!=target:
        off=next(i for i,(x,y) in enumerate(zip(target,actual)) if x!=y)
        raise ValueError((tag,off,len(actual),target[off:off+16].hex(),actual[off:off+16].hex()))
    row=[tag,h,mask,n,name,priv,route,len(table),sent,len(actual),aligned(n)*68,med(t[route]),med(t[dense]),med(t[tiles]),
         relative(t[dense],t[route]),relative(t[tiles],t[route]),relative(t[tiles],t[dense]),
         med(first[dense]),med(post[dense]),med(first[tiles]),med(post[tiles])]
    print(tag,*row[7:],flush=True)
    return row
fields='tag hash mask groups order private route columns ranges bytes workgroups stock dense tile dense_pct tile_pct vs_dense_pct dense_first dense_last tile_first tile_last'
def run(key,mode):
    h,mask,priv,route=key.split('-')
    assert (fa/'tiles.mm').read_text()==tile_host() and writer()==(samples/'compact.metal').read_text()
    main=next(x for x in family if x.startswith(h))
    sizes=[1,17,64,256,512,1024] if h=='776d' and route=='msc' else [16,64,256,1024]
    data=[]
    for n in sizes:
        for name in ['row','random']:data.append(run_case(main,int(mask),n,name,int(priv),route,mode))
    store_table(sparse/f'tile-{key}.csv',fields,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('tiles',tile_host())
    else:
        for key in sys.argv[2:]:run(key,sys.argv[1])
