"""Observe sample results before downstream arithmetic and independently
reconstruct the nearest and equal-weight trilinear results on the CPU.
"""
from gather_views import *
import struct
def build_samples():
    for name,src in [('raw',gpu()),('rawhalf',edit('half')),('rawpoint',edit('point'))]:
        ir=src[:src.index('  %word0 =')]
        ops=re.findall(r'^  (%g\d+) = (?:extractvalue \{ <4 x float>, i8 \} %g\d+, 0|call <4 x float> @air.convert.f.v4f32.f.v4f16\(<4 x half> %t\d+h\))$',ir,re.M)
        assert len(ops)==5
        for i in range(16):
            slot,channel=divmod(i,3) if i<15 else (4,3)
            ir+=f'''  %result{i} = extractelement <4 x float> {ops[slot]}, i32 {channel}
  %word{i} = bitcast float %result{i} to i32
  %ox{i} = add i32 %base, {i}
  %dst{i} = getelementptr i32, i32 addrspace(1)* %outputs, i32 %ox{i}
  store i32 %word{i}, i32 addrspace(1)* %dst{i}, align 4
'''
        ir+=src[src.index('  ret void\n'):]
        compile_ir(name,ir)
def compare(label):
    dest=r/label
    grid=struct.unpack('<655360e',(folder/'textures.bin').read_bytes())
    with (dest/'samples.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case words fp_vs_exact fp_vs_rne half_vs_fp half_vs_rne point_vs_nearest max_fp max_half'.split())
        for key in json.loads((dest/'manifest.json').read_text())['cases']:
            inputs=memoryview((folder/f'{key}.bin').read_bytes()).cast('f')
            gpu,half,point=[memoryview((dest/f'{key}-{name}.bin').read_bytes()).cast('f') for name in ['raw','rawhalf','rawpoint']]
            assert len(inputs)==len(gpu)==len(half)==len(point)==32768*16
            exact=rounded=delta=h_delta=p_delta=0;maxerr=maxhalf=0.
            sign=collections.Counter()
            for j in range(0,len(inputs),16):
                x,y,z=(math.floor(32*v) for v in (inputs[j+12],inputs[j+11],math.sqrt(inputs[j+8])))
                assert 0<=min(x,y,z) and max(x,y,z)<32
                at=x+32*(y+32*z)
                if key=='6':
                    indices=[max(0,x+i)+32*(max(0,y+j0)+32*max(0,z+k))
                        for i in [0,-1] for j0 in [0,-1] for k in [0,-1]]
                for c in range(16):
                    s,axis=divmod(c,3) if c<15 else (4,3)
                    pos=s*32768*4+axis
                    near=grid[pos+at*4]
                    expected=sum(grid[pos+4*i] for i in indices)/8 if key=='6' else near
                    rne=struct.unpack('<e',struct.pack('<e',expected))[0]
                    a,b,p=gpu[j+c],half[j+c],point[j+c]
                    if a!=expected:
                        assert a==struct.unpack('<e',struct.pack('<e',a))[0]
                        if a==rne:kind='nearest'
                        else:kind='other'
                        sign[(kind,'tie' if abs(a-expected)==abs(rne-expected) and a!=rne else 'unique or same',
                              'toward' if abs(a)<abs(expected) else 'away')]+=1
                    exact+=a!=expected;rounded+=a!=rne
                    delta+=b!=a;h_delta+=b!=rne;p_delta+=p!=near
                    maxerr=max(maxerr,abs(a-expected));maxhalf=max(maxhalf,abs(b-expected))
            row=[key,len(gpu),exact,rounded,delta,h_delta,p_delta,maxerr,maxhalf]
            w.writerow(row);print(*row)
            if key=="6":print(sign)
def execute():
    label='gsamples'
    dest=r/label;dest.mkdir()
    cases='06';paths=['raw','rawhalf','rawpoint']
    files=[folder/'run',*input_files(cases),*[folder/(s+'.metallib') for s in paths]]
    (dest/'manifest.json').write_text(json.dumps(dict(cases=cases,paths=paths,
        inputs={f.name:sha(f) for f in files}),indent=2))
    with (dest/'times.csv').open('w') as f,(dest/'run.log').open('w') as log:
        sp.run([folder/'run',folder,dest,'2','1',cases,*paths],stdout=f,stderr=log,check=True)
    with (dest/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],stdout=log,stderr=log,check=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build_samples()
        elif arg=='device':execute()
        elif arg=='check':compare('gsamples')
        else:raise ValueError(arg)
