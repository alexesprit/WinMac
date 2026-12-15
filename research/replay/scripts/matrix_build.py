"""Offline, non-fast-math hardware paths and a strict Metal lane-map calibration."""
from matrix_inputs import *
import view_combo
def build(task,tag,msl,driver=None):
    out=data/tag;log=raw/tag
    if task=='run':
        for p in out,log:p.mkdir(exist_ok=True)
    args=['metal','-std=metal4.0','-fno-fast-math','-mmacosx-version-min=26.0',
          '-fmodules-cache-path='+str(data/'cache'),'-c',str(msl),'-o','shader.air']
    bins=[args,['metal','shader.air','-o','shader.metallib']]
    if driver:
        bins.append(['xcrun','clang','-O3','-ffp-contract=off','-fobjc-arc','-I',str(src),str(driver),'-framework','Metal','-framework','Foundation','-o','host'])
    def text(x):return json.dumps(x,indent=2)
    inputs=dict(msl=sha(msl),driver=sha(driver) if driver else '',archive=sha(src/'archive.h'),
                compiler=sha(Path(shutil.which('metal'))),commands=bins)
    if task=='run'and not(log/'build.json').exists():
        assert not (out/'shader.metallib').exists()
        with (log/'compile.log').open('x')as l:
            for cmd in bins:sp.run(cmd,cwd=out,check=True,stdout=l,stderr=l)
        with (out/'shader.ll').open('xb')as l:
            sp.run(['metal-opt','-S','-passes=verify','shader.air','-o','-'],cwd=out,stdout=l,check=True)
    outputs={p:sha(out/p)for p in ['shader.metallib','shader.ll','shader.air']+(['host']if driver else [])}
    assign(task,log/'build.json',text(dict(inputs=inputs,outputs=outputs)))
    return out,log
def lane(task,tag):
    out,log=build(task,tag,src/'matrix_lane.metal',src/'matrix_lane.m')
    if task=='run' and not (log/'ownership.csv').exists():
        held=view_combo.lock()
        assign(task,log/'ownership.csv',sp.check_output([out/'host',out/'shader.metallib']))
    a=rows(log/'ownership.csv')
    b=[int(r['fp32'])for r in a]
    assert sorted(b)==list(range(64))
    assert all(len(set(list(r.values())[1:]))==1 for r in a)
    for k in range(0,64,8):print(b[k:k+8])
    for lane in range(32):
        x=2*(lane&1)+((lane>>1)&4)
        y=((lane>>1)&3)+((lane>>2)&4)
        assert b[y*8+x:y*8+x+2]==[2*lane,2*lane+1]
    save(log/'slots.csv','lane x0 y0 x1 y1',[[j,*[loc for i in [2*j,2*j+1]for loc in [b.index(i)%8,b.index(i)//8]]]for j in range(32)],task)
if __name__=='__main__':
    task,stage,tag=sys.argv[1:];locations(task)
    if stage=='lane':lane(task,tag)
    elif stage=='compile':build(task,tag,src/'matrix_lane.metal',src/'matrix_lane.m')
    elif stage=='gpu':build(task,tag,src/'matrix_hardware.metal')
    else:raise ValueError(stage)
