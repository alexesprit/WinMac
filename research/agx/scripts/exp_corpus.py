"""Independent panel selected by availability and hash before inspecting deltas."""
from exp_fit import *
def inventory():
    print('frozen',version())
    source=base.parent/'msc/artifacts';seen=known();held={}
    # One original profile per hash. Prefer controls to changed emitters.
    for sub,suffix in [('lds-panel','off'),('reuse-panel','off'),('reader-panel','ref'),
                      ('first-panel/programs','base'),('inner/panel','base'),('inner/guard','base'),
                      ('panel','a'),('demand-panel','signed')]:
        for p in sorted((source/sub).glob('????????????????-'+suffix+'.metallib.archive.bin')):
            key=p.name[:16]
            if key in seen:continue
            lib=str(p)[:-len('.metallib.archive.bin')]
            ir=Path(lib+'-typed.original.ll');dx=Path(lib+'.dxil.dis')
            assert ir.is_file() and dx.is_file()
            shape,=re.findall(r'; NumThreads=\((\d+,\d+,\d+)\)',dx.read_text())
            b=p.read_bytes();text=ir.read_text()
            calls=Counter(v[2] for v in matcher.finditer(text))
            live=calls['exp2']+calls['log2']
            number=text.count('call fast float @air.fast_exp2.f32')+text.count('call fast float @air.fast_log2.f32')
            assert number<=live
            existing=dict(scan(b));modern=dict(new.scan(b))
            held[key]=[str(Path(lib).relative_to(source)),shape.replace(',','x'),len(b),live,calls['rsqrt'],len(existing),len(modern),
                       digest(b),digest(Path(lib+'.metallib').read_bytes()),digest(ir.read_bytes())]
            seen.add(key)
    with (rawdir/'candidates.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash src shape size logexp rsqrt prior modern code lib air'.split())
        for h,row in held.items():w.writerow([h,*row])
    c=Counter()
    for q in held.values():c[q[3]>0,q[6]>0]+=1
    print(len(held),c,'air,rsqrt,prior,modern',*[sum(z[i] for z in held.values()) for i in (3,4,5,6)])
if __name__=='__main__':inventory()

