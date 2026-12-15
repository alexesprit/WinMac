"""Extends the local typed tester, keeping the original replay and references intact."""
from typed_lane import *
import importlib.util
import typed_device,typed_time
b=root/'rt/artifacts/water'
l=root/'rt/raw/water'
for d in (b,l):d.mkdir(exist_ok=True)
# The existing runner resolves its output directories in module scope.
spec=importlib.util.spec_from_file_location('study_resource_host',typed_device.__file__)
device=importlib.util.module_from_spec(spec)
spec.loader.exec_module(device)
device.space=b;device.save=l
def subst(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after)
def prepare():
    for suffix in ('.ops','.slots'):shutil.copyfile(space/(focus+suffix),b/(focus+suffix))
    shutil.copyfile(space/'ops.h',b/'ops.h')
    code=(space/'typed_inputs.hpp').read_text()
    code=subst(code,'    unsigned variant;',r'''    unsigned variant;
    std::map<U,U> levels;''')
    code=subst(code,'                }else assert(false);',r'''                }else if(op==6){
                    assert(j>=320 && j<352 && !tex.count(j) && value>=256 && value<=4096 && n<=6);
                    assert(off==0 || off==1);
                    Image t;t.kind=1;t.w=value;t.h=t.d=1;
                    levels[j]=n;
                    for(U x=0;x<value;x++){
                        V p={};
                        if(off) p={word((float(x%37)+1)*0.015625f),word((float(j-320)+1)*0.03125f),word(0.0625f),word(1.0f)};
                        t.data.push_back(p);
                    }
                    tex[j]=std::move(t);
                }else if(op==7){
                    assert(j==275 && n<=32 && off<16 && value<=32);
                    for(U i=0;i<32768;i++){
                        U r=((i>>off)%n)+1;
                        views[j][i]=r>value?0:(16384u | r);
                    }
                }else assert(false);''')
    (b/'typed_inputs.hpp').write_text(code)
def host():
    for target in ['device','timer']:
        src=(space/(target+'.mm')).read_text()
        src=subst(src,'U slot,Image &im){','U slot,Image &im,U levels){')
        src=subst(src,'Entry h[320]','Entry h[352]')
        src=subst(src,'    Texture t=[dev newTextureWithDescriptor:td]',r'''    if(slot>=320) {
        check(im.kind==1 && im.h==1,@"one-dimensional view");
        td.mipmapLevelCount=levels;
    }
    Texture t=[dev newTextureWithDescriptor:td]''')
        src=subst(src,'        auto t=makeImage(dev,q,idx,im);',r'''        auto t=makeImage(dev,q,idx,im,idx>=320?in.levels.at(idx):1u);
        if(idx>=320){
            check(t.width==im.w && t.mipmapLevelCount==in.levels.at(idx),@"dimensions");
            for(U lev=1;lev<t.mipmapLevelCount;lev++){
                U width=im.w>>lev;
                [t replaceRegion:MTLRegionMake2D(0,0,width,1) mipmapLevel:lev withBytes:im.data.data() bytesPerRow:width*16];
            }
        }''')
        device.buildhost(src,target)
def buildtrace():
    s=(space/'lanes.cpp').read_text()
    s=subst(s,'slot>=320','slot>=352')
    s=subst(s,'v={im.w,im.h,im.d,1};break;','v={im.w,im.h,im.d,slot>=320?in.levels.at(slot):1u};break;')
    s=subst(s,'static bool own=false;',r'''static bool own=false,bylane=false;
static U trace[32][17];''')
    s=subst(s,'case OP_first32:if(own',r'''case OP_first32:
            if(k==88230 || k==88269){
                U z=k==88230?4:7;
                ++trace[lane][z];
                trace[lane][z+1]=mask;trace[lane][z+2]=first;
                if(bylane){out=a;break;}
            }
            if(own''')
    s=subst(s,'    if(k==78294){',r'''    if(k==1652 || k==1654)trace[lane][0]=b;
    if(k==88227){
        trace[lane][1]=U(regs[84815][lane]);trace[lane][2]=U(regs[87321][lane]);
        trace[lane][3]=U(out)>>5;
    }
    if(k==88306){
        trace[lane][10]=U(regs[88267][lane]);
        trace[lane][11]=U(regs[88301][lane]);
    }
    if(k==88363||k==88406||k==88461)trace[lane][k==88363?12:k==88406?13:14]=b;
    if(k==88240)trace[lane][15]=U(out);
    if(k==88280)trace[lane][16]=U(out);
    if(k==78294){''')
    s=subst(s,'    own=getenv','    bylane=getenv("DIM_LANE")!=nullptr;\n    own=getenv')
    s=subst(s,'        if(run(in,argc>6?atoi(argv[6]):0))return 3;',r'''        memset(trace,0,sizeof(trace));
        if(run(in,argc>6?atoi(argv[6]):0))return 3;
        for(U j=0;j<32;j++){
            fprintf(stderr,"dim %u %u",grp,j);
            for(U x:trace[j])fprintf(stderr," %u",x);
            fprintf(stderr,"\n");
        }''')
    (b/'walk.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,b/'walk.cpp','-o',b/'walk'],check=True)
if __name__=='__main__':
    for op in sys.argv[1:]:{'prepare':prepare,'build':buildtrace,'host':host}[op]()
