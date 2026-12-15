"""CPU mip control on RGBA16Float, 4 mip levels, point within levels."""
from inner_lod import *
def build_host():
    harness()
    s=(tree/'dynamic.m').read_text().replace('?32:65536','?128:262144').replace('MTLSizeMake(n/32','MTLSizeMake(n/128').replace('i=0;i<n;i++','i=0;i<n/4;i++')
    s=s[:s.index('static unsigned pixel')]+(root/'msc/src/lod.inc').read_text()+s[s.index('int main('):]
    s=s.replace('MTLPixelFormatR32Float','MTLPixelFormatRGBA16Float').replace('mipmapped:NO','mipmapped:YES')
    s=s.replace('sd.minFilter=', 'sd.mipFilter=MTLSamplerMipFilterLinear;sd.minFilter=')
    s=s[:s.index('        float texels')]+'''        for(unsigned l=0;l<4;l++){
            unsigned dim=8>>l;
            _Float16 texels[64*4];
            for(int j=0;j<dim*dim;j++)for(unsigned ch=0;ch<4;ch++)
                texels[j*4+ch]=pixel(i,j%dim,j/dim,l,ch);
            [t replaceRegion:MTLRegionMake2D(0,0,dim,dim) mipmapLevel:l withBytes:texels bytesPerRow:dim*8];
        }
''' +s[s.index('        heap[i].object='):]
    s=s[:s.index('            words[i]=')]+'''            words[4*i]=tex|(sampler<<5)|(live<<7);
            active+=live;
            float u=(((int)(r&31)-8)+0.5f)/8.0f, v=(((int)((r>>5)&31)-8)+0.5f)/8.0f;
            unsigned step=(r>>10)%7u;
            float level=0.5f*step;
            float in[3]={u,v,level};
            memcpy(words+4*i+1,in,12);
            for(unsigned ch=0;ch<4;ch++){
                float lower=sample(tex,sampler,u,v,step/2,ch);
                float upper=sample(tex,sampler,u,v,(step+1)/2,ch);
                float value=live?(lower+upper)*0.5f:0;
                memcpy(&want[4*i+ch],&value,4);
            }
        }
''' +s[s.index('        save([NSString stringWithFormat:@"%s.inputs"'):]
    s=s.replace('Texture> t in textures','Texture> t in textures')
    (tree/'mips.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal','-I',root/'msc/src',tree/'mips.m','-o',tree/'mips'],check=True)
def run(label,mode):
    path=raw/label;path.mkdir()
    with (path/'summary.csv').open('w',buffering=1) as out:
        w=csv.writer(out);w.writerow('case variant median_us min_errors max_errors main_B active'.split())
        for c in programs:
            libs=[fixtures/f'tex_{c}_{v}.metallib' for v in mode]
            for j,name in enumerate(('uniform','two','mixed','unique','samplers','random')):
                f=c+'_'+name
                sample=path/(f+'.csv')
                env=dict(os.environ,DEST=str(path),FIXTURE=f,DIST=str(j))
                if c=='maskedlevels':env['MASKED']='1'
                with sample.open('w') as log,(path/(f+'.log')).open('w') as err:
                    sp.run([tree/'mips',*libs],env=env,stdout=log,stderr=err,check=True)
                if j==0:
                    with (path/'archives.log').open('a') as log:
                        sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=log,check=True)
                rows=list(csv.DictReader(sample.open()))
                for v,l in zip(mode,libs):
                    group=[r for r in rows if r['name']==l.stem]
                    assert all(r['guards']=='0' for r in group)
                    median=statistics.median(float(r['us']) for r in group if int(r['trial'])>=2)
                    errors=[int(r['errors']) for r in group]
                    line=[f,v,round(median,4),min(errors),max(errors),Path(str(l)+'.archive.bin').stat().st_size,group[0]['active']]
                    w.writerow(line)
                    print(*line,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build_host()
    else:run(sys.argv[1],sys.argv[2:] or variants)
