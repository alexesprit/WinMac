"""Replace an actual GPU-visible B descriptor after a snapshot. Keep both views resident."""
from matrix_descriptors import *
active=['fp16','duplicate','sge08','mxe08','sgq08','mpq16','mpv16','sgp08']
def rebound(tag):
    t=code(tag)
    t=once(t,' BOOL use_guard=v>=6;',' BOOL use_guard=v>=2;')
    start=t.index('static int probe_code(')
    stop=t.index('static void evidence(',start)
    t=t[:start]+'''static id<MTLBuffer> replacements[33];
static id<MTLTexture> replacementViews[33];
static int probe_code(const char *variant,int j){return j%3!=0;}
static void buildView(int h,int j,int fl){
    // In one third move B to a different, valid position. In the other
    // third give the same starting byte the other supported format.
    uint32_t size=h==1?2:8;
    BOOL useFloat=j%3==2?!fl:fl;
    unsigned pos=j%3==1?64:128;
    id<MTLBuffer> r=b[j];
    MTLPixelFormat fmt=useFloat?(h==1?MTLPixelFormatR16Float:MTLPixelFormatRGBA16Float):
                              (h==1?MTLPixelFormatR16Uint:MTLPixelFormatRGBA16Uint);
    const NSUInteger length=r.length-pos;
    MTLTextureDescriptor *d=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:fmt
        width:length/size resourceOptions:r.resourceOptions usage:3];
    id<MTLTexture> v=[r newTextureWithDescriptor:d offset:pos bytesPerRow:length];
    check(v!=nil,@"rebound texture");
    replacementViews[j]=v;
    replacements[j]=buf(sizeof(Entry)+4);
    Entry *s=replacements[j].contents;
    *s=(Entry){r.gpuAddress+pos,v.gpuResourceID._impl,viewHeader(fmt,pos,0)};
    uint32_t meta=(useFloat?0:0x80000000u)|size;
    memcpy(s+1,&meta,4);
}
'''+t[stop:]
    start=t.index('       int test=probe_code(')
    t=t[:start]+'''       check(!copy.test,@"artificial fault");
'''+t[t.index('       NSUInteger offset=',start):]
    t=once(t,'        prepare_proof(h,j,&proof[j]);','''        prepare_proof(h,j,&proof[j]);
        buildView(h,j,fl);''')
    t=once(t,' id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];',''' int bSlot=viewSlot+(h==1);
 id<MTLBlitCommandEncoder> blit=[cb blitCommandEncoder];
 for(int j=0;j<count;j++)if(j%3){
    memcpy((Entry*)heap[j].contents+bSlot,proof[j].entries+(h==1),sizeof(Entry));
    memcpy((uint32_t*)types[j].contents+bSlot,proof[j].flags+(h==1),4);
    [blit copyFromBuffer:replacements[j] sourceOffset:0 toBuffer:heap[j] destinationOffset:bSlot*sizeof(Entry) size:sizeof(Entry)];
    [blit copyFromBuffer:replacements[j] sourceOffset:sizeof(Entry) toBuffer:types[j] destinationOffset:4*bSlot size:4];
 }
 [blit endEncoding];
 id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];''')
    t=once(t,'[e useResource:tex[j][0] usage:3];','''if(j%3)[e useResource:replacementViews[j] usage:3];
   [e useResource:tex[j][0] usage:3];''')
    return once(t,' capture(h,v,t,policy,fl,count);',''' for(int j=0;j<count;j++)if(j%3){
    check(!memcmp((Entry*)heap[j].contents+bSlot,replacements[j].contents,sizeof(Entry)),@"post-blit view");
    check(!memcmp((uint32_t*)types[j].contents+bSlot,(Entry*)replacements[j].contents+1,4),@"post-blit flag");
 }
 capture(h,v,t,policy,fl,count);''')
def test(task,tag,label):
    gen=lambda:rebound(tag)
    if label=='build':
        host(task,tag+'rebind',gen())
        return
    link(task,tag,label,active)
    adapt(execute,source=gen)(task,label,tag,0,2,8,0,keys=active,driver=tag+'rebind')
    d=raw/label;table=[]
    for row in (d/'load.log').read_text().splitlines():
        if row.startswith('decisions,'):
            _,h,v,*parts=row.split(',')
            expected=11 if int(h)else 5
            assert list(map(int,parts))==[expected,expected*2,0,0,0,0]
            table.append([h,v,*parts])
    assert len(table)==18
    save(d/'decisions.csv','h name pass snapshot format shape bounds overlap',table,task)
    old={(r['h'],r['j']):r['digest']for r in rows(raw/'taggedI/outputs.csv')if r['kernel']=='fp16'}
    updated=[]
    for r in rows(d/'outputs.csv'):
        kind=int(r['j'])%3
        diff=r['digest']!=old[r['h'],r['j']]
        updated.append([r['h'],r['j'],r['kernel'],kind,int(diff),r['bad']])
    save(d/'binding.csv','h j name test changed mismatch',updated,task)
    for k in range(3):
        sel=[r for r in updated if r[3]==k]
        print('mode',k,'arrays',len(sel),'changed',sum(r[4]for r in sel),'disagreed',sum(int(r[5])for r in sel))
    assert all(r[-1]=='0' and r[4]==(r[3]==1)for r in updated)
if __name__=='__main__':test(*sys.argv[1:])
