"""Break-even screen for prefix dispatches. Keep physical textures, volume
ownership and all PSOs fixed. Only list length, its order and clear vary.
"""
from family_device import *
from functools import lru_cache
sparse=fr/'sparse';sparse.mkdir(exist_ok=True)
def custom_host():
    s=driver()
    s=model.replace(s,'NSMutableArray<id<MTLBuffer>> *lists=[NSMutableArray array];','''NSMutableArray<id<MTLBuffer>> *full=[NSMutableArray array],*headers=[NSMutableArray array];''')
    s=model.replace(s,'[lists addObject:rows];','''[full addObject:rows];
        auto head=[dev newBufferWithLength:rows.length options:MTLResourceStorageModeShared];
        assert(head && head.gpuAddress%16==0);
        memset(head.contents,0xb7,head.length);[headers addObject:head];''')
    s=model.replace(s,'        bool split=',r'''        bool partial=[build containsString:@"-head-"];
        auto lists=partial?headers:full;
        NSUInteger bytes=partial?3712*16:nbytes;
        bool split=''')
    return model.replace(s,'range:NSMakeRange(guard,nbytes)','range:NSMakeRange(guard,bytes)')
def original(h,mask):
    _,_,_,priv=next(item for item in panels() if item[0]==h and item[2]==mask)
    return f'grid-{h[:4]}-short-{mask}-{priv}'
@lru_cache(None)
def sources(h,mask):
    p=Program(h);b=p.handles()
    group,=[k for k,q in p.d.items() if q[2:3]==['dx.op.groupId.i32']]
    users=lambda k:[x for x,v in p.d.items() if k in v]
    tests=users(group)
    if len(tests)==1:
        start=tests[0]
        assert p.d[start][:3]==['i32','bin','Add']
        tests=users(start)
    assert len(tests)==2
    assert all(p.d[k][2].startswith('dx.op.bufferLoad.') and b[p.d[k][4]][1]==273 for k in tests)
    table,env=authorize(h,'short',mask)
    prev=original(h,mask);meta=json.loads((fr/prev/'meta.json').read_text())
    i=meta['kinds'].index('msc')
    source={slot:fa/prev/f'gpu-{i}-{slot}.bin' for slot in range(281,291)}
    for q in read(fr/prev/'host.csv'):assert sha(source[int(q['slot'])])==q['msc']
    return table,env,source
def permutation(listkey):
    assert listkey in ['msc','msc-random','msc-morton','msc-col','msc-block']
    tape=(out/'order0-776d-0'/(listkey+'.list')).read_bytes()
    coords=struct.unpack('<1024I',tape)
    assert set(coords)=={x+256*y for x in range(32) for y in range(32)}
    return coords
def subset(h,mask,n,listkey):
    table,env,orig=sources(h,mask)
    entries=permutation(listkey)[:n]
    which={(word%256,word//256):k for k,word in enumerate(entries)}
    group={(x,y):which[(x*3+2)//8,(y*3+2)//4] for x,y in table if ((x*3+2)//8,(y*3+2)//4) in which}
    assert len(which)==n and set(group.values())==set(range(n))
    return {xy:table[xy] for xy in group},group,env,orig
def predict(slot,table,source,entries):
    before=source.read_bytes()
    sentinel=struct.pack('<4f',*(.25+(i+slot%7)/32 for i in range(4)))
    buf=bytearray(sentinel*(len(before)//16))
    if slot in [283,284]:
        assert len(before)==16*86*43*72
        for x,y in table:
            p=16*(x+86*y)
            for z in range(68):
                buf[p:p+16]=before[p:p+16];p+=16*86*43
    else:
        assert len(before)==16*256*128
        for e in entries:
            p=16*(8*(e%256)+256*4*(e//256))
            for dy in range(4):
                buf[p:p+128]=before[p:p+128];p+=16*256
    return buf
def surfaces(tag,h,mask,mode):
    d,rec,meta,t,first,post=provenance(tag)
    key=meta['env']['STUDY_LIST'];n=meta['groups']
    table,groups,env,orig=subset(h,mask,n,key)
    assert all(meta['env'][k]==v for k,v in env.items())
    assert meta['layout']==sha(model.fm/(h+'.slots')) and meta['hash']==h and meta['case']=='short'
    entries=permutation(key)
    assert (d/(key+'.list')).read_bytes()==struct.pack('<1024I',*entries)
    checks=[];vol={}
    for slot in range(281,291):
        want=predict(slot,table,orig[slot],entries[:n])
        digest=hashlib.sha256(want).hexdigest()
        if slot in (283,284):vol[slot]=want
        for j,k in enumerate(meta['kinds']):
            actual=d/f'gpu-{j}-{slot}.bin';same=sha(actual)==digest
            checks.append([tag,k,slot,len(want),digest,sha(actual),int(same)])
            if not same:
                data=actual.read_bytes()
                q=next(i for i,(a,b) in enumerate(zip(data,want)) if a!=b)
                print('unexpected',tag,k,slot,q,flush=True)
    store_table(rec/'images.csv','tag build slot bytes expected actual equal',checks,mode)
    assert all(c[-1] for c in checks)
    return table,groups,[vol[284],vol[283]],(d,rec,meta,t,first,post)
def corrected(blob,table):
    # After a header-only clear, every unused plane must still be poison.
    result=bytearray(blob)
    for i in range(stride):
        count=len(table.get((i%86,i//86),[]))
        for j in range(2*count+1,13):
            q=16*(i+stride*j)
            assert result[q:q+16]==b'\xb7'*16
            result[q:q+16]=bytes(16)
    return result
def stagefile(h,k):return stage(h,k.replace('-head-','-slot-'))
def panel(h,mask,n,name,priv,mode):
    key='msc' if name=='row' else 'msc-'+name
    tag=f'sparse-{h[:4]}-{mask}-{n}-{name}-{priv}'
    kinds=['msc','msc-slot-voxel','msc-head-voxel']
    if name!='row':kinds.reverse()
    exe=fa/f'clear{priv}';sets=1;trials=12
    _,_,env,_=subset(h,mask,n,key)
    if mode=='run' and not (fr/tag).exists():
        invoke(tag,h,'short',kinds,exe,model.fm/(h+'.slots'),n,sets,trials,priv,key,stagefile,env)
    table,groups,vol,(d,rec,meta,t,first,post)=surfaces(tag,h,mask,mode)
    assert (meta['exe'],meta['groups'],meta['private'],meta['sets'],meta['trials'],meta['kinds'],meta['env']['STUDY_LIST'])==(sha(exe),n,priv,sets,trials,kinds,key)
    full='msc-slot-voxel';head='msc-head-voxel'
    for k in kinds:
        p=d/(k+'.metallib')
        assert sha(p)==sha(stagefile(h,k))
        assert sha(Path(str(p)+'.archive.bin'))==sha(fa/'pso'/f'{h}-msc-{int(k!= "msc")}.metallib.archive.bin')
    assert sha(postfile(d,full))==sha(postfile(d,head))
    sent,vox,_=check_spans(d,full,table,vol,'span6layers')
    assert vox==68*len(table)
    assert corrected((d/(head+'.records')).read_bytes(),table)==(d/(full+'.records')).read_bytes()
    row=[tag,h,mask,n,name,priv,len(table),sent,med(t['msc']),med(t[full]),med(t[head]),
         relative(t[full],t['msc']),relative(t[head],t['msc']),relative(t[head],t[full]),med(first[head]),med(post[head])]
    print(tag,*row[6:],flush=True)
    return row
header='tag hash mask groups order private columns ranges stock full head full_pct head_pct clear_pct first post'
def series(h,mask,priv,mode):
    assert (fa/'clear.mm').read_text()==custom_host()
    data=[]
    for n in [16,64,256,512,1024]:
        for name in ['row','random']:data.append(panel(h,mask,n,name,priv,mode))
    store_table(sparse/f'{h[:4]}-{mask}-{priv}.csv',header,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('clear',custom_host())
    else:
        for key in sys.argv[2:]:
            h,mask,priv=key.split('-')
            series(next(k for k in family if k.startswith(h)),int(mask),int(priv),sys.argv[1])
