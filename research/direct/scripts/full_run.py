"""Use the original streaming test runner with a CBV and a nonzero heap base."""
from pathlib import Path
import subprocess as sp,sys,os,csv,statistics as st,hashlib
root=Path(__file__).resolve().parents[2]
d=root/'direct/artifacts/full'
def build():
    s='#include "oracle.h"\n'+(root/'msc/src/run.m').read_text()
    s=s.replace('#include "oracle.h"','#include <stdint.h>\n#include <string.h>\n#include <stdlib.h>\n#include <math.h>\n#include "oracle.h"')
    s=s.replace('    uint64_t heap[]={x.gpuAddress,0,n*4,y.gpuAddress,0,n*4};','''
    const char *name=getenv("PROGRAM");
    BOOL composition=!strncmp(name,"probe_",6);
    BOOL differential=!strcmp(name,"arithmetic")||composition;
    if(composition && (!strcmp(name,"probe_long") || !strcmp(name,"probe_serial") ||
                      !strcmp(name,"probe_mac") || !strcmp(name,"probe_short"))){
        // Place every half input in both positions. Mix finite operands and
        // signed exceptional inputs with exact 1.5, 683/1024 and a min subnormal.
        const uint16_t mix[]={0,0x8000,1,0x8001,0x7c00,0xfc00,0x7d01,0xfe25,
                              0x3e00,0x3956,0x3c00,0xbc00,0x03ff,0x0400,0x7bff,0xfbff};
        for(unsigned h=0;h<65536;h++){
            a[4*h]=h|((65535-h)<<16);
            a[4*h+1]=0x39563e00;
            a[4*h+2]=0x00010001;
            a[4*h+3]=0x3c00bc00;
            a[4*(65536+h)]=(h<<16)|h;
            for(int l=0;l<3;l++)a[4*(65536+h)+l+1]=
                mix[(h>>(4*l))&15] | ((uint32_t)mix[(h>>(12-4*l))&15]<<16);
        }
    }
    if(!strcmp(name,"widen"))for(int l=0;l<65536;l++)a[l]=(uint32_t)l;
    unsigned slot=atoi(getenv("SLOT"));
    check(slot<=5,nil,"slot");
    id<MTLBuffer> dummy=[d newBufferWithLength:n*4 options:0];
    memset(dummy.contents,0x67,n*4);
    id<MTLBuffer> root=[d newBufferWithLength:256 options:0];
    ((uint32_t *)root.contents)[4]=slot*32;
    uint64_t heap[7][3]={};
    for(int k=0;k<7;k++){heap[k][0]=dummy.gpuAddress;heap[k][2]=n*4;}
    heap[slot][0]=x.gpuAddress; heap[slot+1][0]=y.gpuAddress;
    uint64_t cbv[]={root.gpuAddress,0,256};
    uint32_t *reference=malloc(n*4);
    if(!differential)for(int l=0;l<n;l++)reference[l]=expect(name,a,l);
''')
    s=s[:s.index('        uint64_t pair')]+'''        [e setBytes:heap length:sizeof heap atIndex:0];
        [e setBytes:zero length:sizeof zero atIndex:1];
        if(strstr(argv[i],"uint-base.dxil.")) [e setBuffer:root offset:0 atIndex:2];
        else [e setBytes:cbv length:sizeof cbv atIndex:2];
        [e useResource:root usage:MTLResourceUsageRead];
        [e useResource:dummy usage:MTLResourceUsageRead|MTLResourceUsageWrite];
'''+s[s.index('        [e useResource:x'):]
    s=s[:s.index('        BOOL scale=')]+'''        if(t==0 && i==1 && differential)memcpy(reference,b,n*4);
        if(!t){
            NSString *path=[@(getenv("DEST")) stringByAppendingPathComponent:[NSString stringWithFormat:@"%d.out",i]];
            check([[NSData dataWithBytes:b length:n*4] writeToFile:path atomically:YES],nil,"save");
        }
        for(int l=0;l<n;l++){
            check(((uint32_t*)dummy.contents)[l]==0x67676767,nil,"guard descriptor");
            if(reference[l]!=b[l]){
                if(!t && errors<4)fprintf(stderr,"%s input %08x expected %08x got %08x\\n",argv[i],a[l],reference[l],b[l]);
                errors++;
            }
        }
'''+s[s.index('        printf("%d,%s,%.5f'):]
    s=s.replace('        if(errors && !rounding)return 2;','')
    (d/'run.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal','-I',root/'direct/src',d/'run.m','-o',d/'run'],check=True)
if __name__=='__main__':
    build()
    if len(sys.argv)<2:sys.exit()
    tag,slot,*names=sys.argv[1:]
    for name in names:
        out=root/'direct/raw'/tag/name
        out.mkdir(parents=True)
        libs=[d/(name+'.metallib')]
        if name.startswith('probe_'):
            libs.extend(d/(name+'.'+v+'.metallib') for v in ('signed','demand'))
        elif name in ('arithmetic','rne','mixed','round','split'):libs.append(d/(name+'.signed.metallib'))
        if not name.startswith('probe_') and name not in ('arithmetic','rtz'):libs.append(d/(name+'.air.metallib'))
        if name in ('mixed','round','split'):libs.append(d/(name+'.bare.metallib'))
        if name=='uint':libs.append(root/'air/artifacts/uint-base.dxil.metallib')
        for variant in os.environ.get('CHECK_VARIANTS','').split():
            libs.append(d/(name+'.'+variant+'.metallib'))
        env=dict(os.environ,PROGRAM=name,SLOT=slot,DEST=str(out))
        if name.startswith('probe_') or name in ('rne','rtz','arithmetic','mixed','round','split'):env['ROUND_TEST']='1'
        with (out/'samples.csv').open('w') as log,(out/'run.log').open('w') as err:
            sp.run([d/'run',*libs],stdout=log,stderr=err,env=env,check=True)
        recs=list(csv.DictReader((out/'samples.csv').open()))
        hashes=[]
        for i,lib in enumerate(libs,1):
            cases=[r for r in recs if r['path']==str(lib)]
            assert len(cases)==14
            hashes.append(hashlib.sha256((out/f'{i}.out').read_bytes()).hexdigest())
            print(name,lib.name,hashes[-1]==hashes[0],max(int(r['errors']) for r in cases),round(st.median(float(r['us']) for r in cases[2:]),2),flush=True)
        sp.run([root/'agx/scripts/extract',*[str(l)+'.archive' for l in libs]],stdout=(out/'native.log').open('w'),check=True)
