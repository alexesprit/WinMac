"""Negative format controls and a sign reversal to disambiguate tie breaking."""
from gather_run import *
import struct
fmt=['wide','negative','unorm']
def host(mode):
    d=folder/mode;d.mkdir(exist_ok=True)
    for c in ['0','6']:
        (d/(c+'.bin')).write_bytes((folder/(c+'.bin')).read_bytes())
    for f in ['tables.bin','raw.metallib','rawhalf.metallib','rawpoint.metallib']:
        (d/f).write_bytes((folder/f).read_bytes())
    data=(folder/'textures.bin').read_bytes()
    values=struct.unpack('<655360e',data)
    if mode=='negative':tex=struct.pack('<655360e',*[-x for x in values]);stride=8
    if mode=='wide':tex=struct.pack('<655360f',*[x+2**-16 for x in values]);stride=16
    if mode=='unorm':tex=bytes(((i*119)^(i>>9))&255 for i in range(len(values)));stride=4
    (d/'textures.bin').write_bytes(tex)
    s=(root/'rt/src/gather.m').read_text()
    if mode=='wide':s=s.replace('MTLPixelFormatRGBA16Float','MTLPixelFormatRGBA32Float')
    if mode=='unorm':s=s.replace('MTLPixelFormatRGBA16Float','MTLPixelFormatRGBA8Unorm')
    s=s.replace('size=8*X*X*X',f'size={stride}*X*X*X').replace('bytesPerRow:X*8 bytesPerImage:X*X*8',
        f'bytesPerRow:X*{stride} bytesPerImage:X*X*{stride}')
    f=d/'run.m';f.write_text(s.replace('"../../replay/src/archive.h"','"archive.h"'))
    sp.run(['clang','-O2','-Wall','-fobjc-arc','-framework','Foundation','-framework','Metal',
            '-I',root/'replay/src',f,'-o',d/'run'],check=True)
def run_format(mode):
    out=r/('gfmt-'+mode);out.mkdir()
    d=folder/mode
    files=sorted(d.glob('*.bin'))+sorted(d.glob('*.metallib'))+[d/'run']
    (out/'hashes.json').write_text(json.dumps({f.name:sha(f) for f in files},indent=2))
    with (out/'times.csv').open('w') as log,(out/'run.log').open('w') as errors:
        sp.run([d/'run',d,out,'3','1','0' if mode=='wide' else '06','raw','rawhalf','rawpoint'],
               stdout=log,stderr=errors,check=True)
    with (out/'extract.log').open('w') as f:sp.run([root/'agx/scripts/extract',*sorted(out.glob('*.archive'))],stdout=f,check=True)
def check():
    with (r/'gather-formats.csv').open('w') as f:
        w=csv.writer(f);w.writerow('format case words half_not_float float_not_exact_half half_not_rne point_not_float sign_reversal_error'.split())
        for mode in ['original',*fmt]:
            out=r/('gsamples' if mode=='original' else 'gfmt-'+mode)
            if mode!='original':
                for name,digest in json.loads((out/'hashes.json').read_text()).items():assert sha(folder/mode/name)==digest
            records=list(csv.DictReader((out/'times.csv').open()))
            assert all(x['guard_errors']==x['repeat_changes']=='0' for x in records)
            for c in '0' if mode=='wide' else '06':
                fp,h,pt=[(out/f'{c}-{name}.bin').read_bytes() for name in ['raw','rawhalf','rawpoint']]
                assert len(fp)==len(h)==len(pt)==2**21
                orig=(r/'gsamples'/f'{c}-raw.bin').read_bytes()
                a,b,p,o=[memoryview(mem).cast('f') for mem in (fp,h,pt,orig)]
                diff=exact=prec=near=sign=0
                for x,y,z,ref in zip(a,b,p,o):
                    half=struct.unpack('<e',struct.pack('<e',x))[0]
                    diff+=int(x!=y);exact+=int(x!=half);prec+=int(y!=half);near+=int(z!=x)
                    sign+=int(x!=-ref)
                row=[mode,c,len(a),diff,exact,prec,near,sign if mode=='negative' else '']
                w.writerow(row);print(*row)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':
            for mode in fmt:host(mode)
        elif arg=='check':check()
        elif arg in fmt:run_format(arg)
        else:raise ValueError(arg)
