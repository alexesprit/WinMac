// Only the vector-specific fixture. Loader, archive and pipeline are inherited
// from the private shape replay driver. The two input buffers and C are disjoint.
static uint16_t bits(H x){uint16_t u;memcpy(&u,&x,2);return u;}
static uint32_t seed;
static H nextWord(int mode,int role,int t){
    seed=1664525u*seed+1013904223u;
    switch(mode){
      case 0:return ((int)(seed>>20)-2048)/4096.f;
      case 1:return (int)((seed>>8)%5)-2;
      case 2:case 3:return role==0?((t&255)/128==3-mode):role==1?1:7;
      case 4:return role==0?(t%256==127):role==1?1:3;
      case 5:return role==0?(t%256==128):role==1?1:3;
      case 6:return role==0?(t%256==255):role==1?1:3;
      case 7:{
        H z;uint16_t u=(seed>>16)&0x83ffu;memcpy(&z,&u,2);
        return role==0?z:role==1?(t&1?-1:1):0;
      }
      case 8:return role==0?(H)(t%4==0?1.5f:t%4==1?0x1p-24f:0):role==1?683/1024.f:0;
      case 9:return 0;
      case 10:{
        H z;uint16_t u=(seed>>16)&0xbfffu;memcpy(&z,&u,2);return z;
      }
      case 11:{
        uint16_t q[]={0,0x8000,1,0x8001,0x3ff,0x400,0x7bff,0xfbff,0x7c00,
            0xfc00,0x7e55,0xfe02,0x3c00,0xbc00,0x4000,0x3800};
        H z;memcpy(&z,q+(seed>>28),2);return z;
      }
      default:abort();
    }
}
static void model(Params p,int h,H *a,H *b,H *c,H *expected){
    for(int j=0;j<p.n;j++){
        H u[64]={};
        float wave=0,full=0;
        for(int y=0;y<64;y++){
            float x[4]={};
            for(int l=0;l<4;l++){
                int k=256*p.s+4*y+l;
                if(k<p.k)x[l]=(float)a[k]*b[h==1?j*p.k+k:k*p.n+j];
            }
            H lo=(H)(x[0]+(float)(H)x[1]),hi=(H)(x[2]+(float)(H)x[3]);
            u[y]=(H)((float)lo+hi);
            if(y<32)wave+=u[y];
            full+=u[y];
        }
        for(int d=32;d;d>>=1)for(int y=0;y<d;y++)u[y]=(H)((float)u[y]+u[y+d]);
        float in=p.s?c[j]:0;
        expected[j]=(H)((float)u[0]+in);
        expected[p.n+j]=(H)((float)(H)wave+in);
        expected[p.n*2+j]=(H)((float)(H)full+in);
    }
}
static FILE *record;
static int nv;
static void experiment(unsigned index,int h,int k,int n,int s,int mode,int slot,int integer,int trials,int reps){
    assert(h>=0&&h<=2&&k>=4&&k<=512&&n>=4&&n<=2048&&n%4==0);
    assert((h!=1||!(k%4))&&s*256<k&&slot>=0&&slot<1024&&integer>=0&&integer<=1);
    assert(reps==1||s==0);
    // Views over allocated padding allow unused channels to be addressed safely.
    unsigned mask[3][3]={{2,0,1},{1,0,2},{1,2,0}};
    Params p={13,8,12,0,1,k,n,s,0};
    int extent[]={k,k*n,n},off[]={p.a*8,p.b*8,p.c*8};
    id<MTLBuffer> res[3],cfg=buf(32),heap=buf((slot+4)*sizeof(Entry)),flags=buf((slot+4)*4);
    id<MTLTexture> tex[3];
    NSData *keep[3];H *items[3];
    memcpy(cfg.contents,&p,32);
    memset(flags.contents,0,flags.length);
    Entry e[4]={};
    seed=365+index;
    for(unsigned a=0;a<3;a++){
        unsigned words=(extent[a]+off[a]+511u)&~255u;
        unsigned pack=(a==1&&h==2)||(a==2&&h==1)?1:4;
        unsigned col=mask[h][a];
        res[a]=buf(words*2);
        memset(res[a].contents,0x5a,words*2);
        items[a]=(H*)res[a].contents+off[a];
        for(int t=0;t<extent[a];t++)items[a][t]=nextWord(mode,a,t);
        keep[a]=[NSData dataWithBytes:res[a].contents length:words*2];
        MTLPixelFormat fmt=integer?(pack==1?MTLPixelFormatR16Uint:MTLPixelFormatRGBA16Uint):
                                    (pack==1?MTLPixelFormatR16Float:MTLPixelFormatRGBA16Float);
        MTLTextureDescriptor *desc=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:fmt
            width:words/pack resourceOptions:res[a].resourceOptions
            usage:MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite];
        tex[a]=[res[a] newTextureWithDescriptor:desc offset:0 bytesPerRow:words*2];
        check(tex[a]!=nil,@"typed view");
        e[col]=(Entry){res[a].gpuAddress,tex[a].gpuResourceID._impl,(1ull<<63)|words*2};
        ((uint32_t*)flags.contents)[slot+col]=(integer?0x80000000u:0u)|words*2;
    }
    e[3]=(Entry){cfg.gpuAddress,0,32};
    memcpy((Entry*)heap.contents+slot,e,sizeof(e));
    struct {uint32_t w[8];uint64_t srv;} top={{0,0,0,0,slot*32},flags.gpuAddress};
    H expected[2048*3],base[2048];
    model(p,h,items[0],items[1],items[2],expected);
    assert(fwrite(expected,2,3*n,record)==3*n);
    for(int t=trials?-3:-1;t<trials;t++)for(int v0=0;v0<nv;v0++){@autoreleasepool{
        int v=t<0?v0:(v0+t)%nv;
        if(!ps[h][v])load(h,v);
        assert(ps[h][v].threadExecutionWidth==32);
        int count=t<0?1:reps;
        memcpy(res[2].contents,keep[2].bytes,res[2].length);
        id<MTLCommandBuffer> cb=[queue commandBuffer];
        id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
        [enc setComputePipelineState:ps[h][v]];
        [enc setBuffer:heap offset:0 atIndex:0];[enc setBuffer:flags offset:0 atIndex:1];
        [enc setBytes:&top length:sizeof(top) atIndex:2];
        [enc useResource:cfg usage:1];[enc useResource:flags usage:1];
        for(int a=0;a<3;a++){
            [enc useResource:res[a] usage:3];[enc useResource:tex[a] usage:3];
        }
        for(int rep=0;rep<count;rep++){
            if(rep)[enc memoryBarrierWithScope:(MTLBarrierScopeBuffers|MTLBarrierScopeTextures)];
            [enc dispatchThreadgroups:MTLSizeMake((n+15)/16,1,1) threadsPerThreadgroup:dims(h)];
        }
        [enc endEncoding];[cb commit];[cb waitUntilCompleted];check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
        for(unsigned a=0;a<2;a++)assert(!memcmp(res[a].contents,keep[a].bytes,res[a].length));
        assert(!memcmp(res[2].contents,keep[2].bytes,off[2]*2));
        int end=(off[2]+n)*2;
        assert(!memcmp((char*)res[2].contents+end,(char*)keep[2].bytes+end,res[2].length-end));
        H *out=items[2];
        if(t==-1){
            assert(fwrite(out,2,n,record)==n);
            if(!v)memcpy(base,out,2*n);
        }
        int diff[4]={};
        for(int j=0;j<n;j++){
            for(int r=0;r<3;r++)diff[r]+=bits(out[j])!=bits(expected[r*n+j]);
            if(t>=-1)diff[3]+=bits(out[j])!=bits(base[j]);
        }
        printf("%u,%d,%d,%d,%d,%d,%d,%d,%d,%s,%d,%d,%.5f,%d,%d,%d,%d,%04x,%04x,%04x,%04x\n",
            index,h,k,n,s,mode,slot,integer,v,names[v],t,count,
            (cb.GPUEndTime-cb.GPUStartTime)*1e6/count,diff[0],diff[1],diff[2],diff[3],
            bits(out[0]),bits(expected[0]),bits(expected[n]),bits(expected[2*n]));
    }}
}
int main(int argc,char **argv){@autoreleasepool{
    assert(argc>=3&&argc<=33&&strcmp(argv[1],"current")==0&&strcmp(argv[2],"fp16")==0);
    nv=argc-1;
    for(int i=0;i<nv;i++)names[i]=argv[i+1];
    dev=MTLCreateSystemDefaultDevice();queue=[dev newCommandQueue];
    check(dev&&queue&&[dev supportsFamily:MTLGPUFamilyApple10],@"M5 Pro");
    fprintf(stderr,"%s\n",dev.name.UTF8String);
    record=fopen("records.bin","wx");assert(record);
    setlinebuf(stdout);
    puts("case,h,k,n,s,mode,slot,integer,id,name,t,count,us,tree,wave,full,base,word,exp0,exp1,exp2");
    int h,k,n,s,mode,slot,integer,trial,reps;
    unsigned j=0;
    while(scanf("%d %d %d %d %d %d %d %d %d",&h,&k,&n,&s,&mode,&slot,&integer,&trial,&reps)==9){
        @autoreleasepool{experiment(j++,h,k,n,s,mode,slot,integer,trial,reps);}
    }
    assert(feof(stdin)&&!fclose(record));return 0;
}}
