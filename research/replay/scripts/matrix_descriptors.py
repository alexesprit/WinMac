"""Control the exact typed metadata and repeated admission cost without modifying the bridge."""
from matrix_admit import *
import matrix_admit as ma
proto=root.parent/'crates/winmac-metal-proto/src/texel.rs'
emitter=root.parent/'crates/winmac-shader/src/emit/shader.rs'
def metadata(task,tag):
    l=raw/tag;d=data/tag
    if task=='run':
        for t in (d,l):t.mkdir(exist_ok=True)
    path=d/'entry.rs';exe=d/'entry'
    files=[proto,emitter,src/'matrix_texel.rs',*[study/f'h{h}-fp16.opts'for h in range(3)]]
    assert all('typed_gap: false'in p.read_text()for p in files[-3:])
    assert 'pub const VIEW_GAP_SHIFT: u32 = 22;'in emitter.read_text()
    assign(task,path,f'#[path="{proto}"] mod texel;\n'+files[2].read_text())
    cmd=['rustc','--edition=2021',str(path),'-o',str(exe)]
    if task=='run'and not exe.exists():sp.run(cmd,check=True)
    assign(task,l/'entries.csv',sp.check_output([exe]))
    assign(task,l/'rust.json',json.dumps(dict(inputs={str(p):sha(p) for p in files},argv=cmd,exe=sha(exe)),indent=2))
    entries=[{k:int(v)for k,v in x.items()}for x in rows(l/'entries.csv')]
    assert len(entries)==120
    for r in entries:
        gap=r['misalign'] if r['allow_fold']else 0
        assert r['meta']==(1<<63)|(gap<<32)|r['bytes']
        assert bool(r['id'])==(r['allow_fold']or not r['misalign'])
    print(len(entries),'Rust metadata checks,',sum(not q['misalign']for q in entries),'aligned')
def manifest(tag):
    cases=[r for r in rows(raw/tag/'entries.csv')if r['allow_fold']=='1']
    def encode(r):
        return '{%s,%s,%s,%sull,%s}'%tuple(r[x]for x in ('metal','view_offset','misalign','meta','width'))
    return 'static const struct {unsigned fmt,offset,gap;uint64_t meta;unsigned width;} runtimeMeta[]={\n'+',\n'.join(map(encode,cases))+'\n};\n'

regular=['fp16','duplicate','sgo08','mxo08','mpe16','mpa16']
variants=regular+['sgp08','sge08','mxe08','sgq08','mpq16','mpv16','sgf08','sgx08','sgm08','sgl08']
def code(tag):
    text=adapt(ma.host_source,keys=variants,direct=regular)()
    pos=text.index('static const char *shared_snapshot(')
    end=text.index('static id<MTLBuffer> a[33]',pos)
    old=text[pos:end]
    valid=once(old,'const u64 length = e.length;', '''if(i<3 && (e.length>>32)!=0x80000000ull) return "header";
        const u64 length=i<3?(uint32_t)e.length:e.length;''')
    text=text[:pos]+old.replace('shared_snapshot(','prior_snapshot(')+valid+text[end:]
    assert text.count('struct shared_args root={{0},types[j].gpuAddress};')==2
    text=text.replace('root={{0},types[j].gpuAddress}','root={{0,0,0,0,viewSlot*32},types[j].gpuAddress}')
    anchor='static double now(void)'
    text=once(text,anchor,manifest(tag)+(src/'matrix_descriptor_checks.inc').read_text()+anchor)
    sub=lambda t,a,b:once(t,a,b)
    for a,b in [
        ('heap[j]=buf(4*sizeof(Entry));types[j]=buf(16);',
         'heap[j]=buf((viewSlot+4)*sizeof(Entry));types[j]=buf(4*(viewSlot+4));'),
        ('MTLTextureDescriptor *d=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:fl?',
         'unsigned shift=i?128:64; unsigned length=W*2-shift;\n  MTLTextureDescriptor *d=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:fl?'),
        ('width:h==1?W:W/4','width:length/(h==1?2:8)'),
        ('[r newTextureWithDescriptor:d offset:0 bytesPerRow:W*2]',
         '[r newTextureWithDescriptor:d offset:shift bytesPerRow:length]'),
        ('Entry *ent=heap[j].contents;','Entry *ent=(Entry*)heap[j].contents+viewSlot;'),
        ('(Entry){r.gpuAddress,tex[j][i].gpuResourceID._impl,r.length}',
         '(Entry){r.gpuAddress+shift,tex[j][i].gpuResourceID._impl,viewHeader(d.pixelFormat,shift,0)}'),
        ('memcpy(types[j].contents,','memcpy((uint32_t*)types[j].contents+viewSlot,'),
        ('(Params){4000,8,12,0,','(Params){3996,4,4,0,'),
        ('        prepare_proof(h,j,&proof[j]);','        checkDescriptors(h,j);\n        prepare_proof(h,j,&proof[j]);')]:
        text=sub(text,a,b)
    return text
def build(task,tag):
    base=data/'co1/vectorized.metal'
    s=(src/'matrix_admit.metal').read_text()
    for view in ('scalar?0:2','scalar?1:0','scalar?2:1'):
        s=once(s,'e['+view+'].meta','uint(e['+view+'].meta)')
    s+='''
kernel void sge08(ARGS){GATE(8) components<false,true,false>(h,r,group,lane);}
kernel void mxe08(ARGS){GATE(8) components<false,false,false>(h,r,group,lane);}
'''
    path=data/tag/'descriptor.metal'
    assign(task,path,base.read_text()+s)
    version(task,tag,'26.2',path,[base,'matrix_components.metal','matrix_admit.metal',
        'matrix_hardware.metal','matrix_reversed.metal','matrix_controls.metal','matrix_reuse.metal'])
    host(task,tag+'seq',code(tag))
def run(task,tag,label,args):
    adapt(ma.run_admission,direct=regular)(task,tag,label,args,variants,lambda:code(tag))
    out=raw/label
    events=[];calls=[]
    for row in (out/'load.log').read_text().splitlines():
        if row.startswith('descriptor,'):events.append(row.split(',')[1:])
        if row.startswith('marked,'):calls.append(list(map(int,row.split(',')[1:])))
    assert len(events)==30 and len(calls)==81
    assert all((r[-1]=='accepted')==(r[1]=='1')for r in events)
    assert all(r[2:]==[2,64,128]for r in calls)
    save(out/'descriptors.csv','h case reason',events,task)
    save(out/'marks.csv','h j accepted_mask a_offset b_offset',calls,task)
    baseline={(r['h'],r['j']):r['digest']for r in rows(raw/'guardI/outputs.csv')if r['kernel']=='fp16'}
    assert len(baseline)==81
    for r in rows(out/'outputs.csv'):
        assert r['digest']==baseline[r['h'],r['j']],(r['kernel'],r['h'],r['j'])
    print('81 baseline outputs unchanged. 810 descriptor decisions agree with expectations.')
if __name__=='__main__':
    task,tag,phase,*args=sys.argv[1:];locations(task)
    if phase=='metadata':metadata(task,tag)
    elif phase=='build':build(task,tag)
    else:run(task,tag,phase,args)
