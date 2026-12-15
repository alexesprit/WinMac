"""Round-trip DXIL loop markers into Apple's converter with stage-by-stage checks."""
from loop_dxil import *
def list_inputs(prefix=''):
    for h in family:
        if not h.startswith(prefix):continue
        for mode in ['00','10','01','11']:yield h,mode,emit(h,mode,'audit')
def check_dx(h,mode,p):
    old=dis(h)
    now=Path(str(p)+'.dis').read_text()
    picks=[s for (_,s),m in zip(select(old),mode) if int(m)]
    if not picks:assert old==now
    else:
        tag,=re.findall(r'^(!\d+) = !\{!"llvm\.loop\.unroll\.disable"\}$',now,re.M)
        marks=re.findall(r'^  (br .+), !llvm\.loop (!\d+)$',now,re.M)
        assert [s for s,n in marks]==picks
        assert len(set(n for s,n in marks))==len(picks)
        for s,n in marks:
            expect=f'{n} = distinct !{{{n}, {tag}}}\n'
            assert now.count(expect)==1
            now=now.replace(expect,'').replace(', !llvm.loop '+n+'\n','\n')
        now=now.replace(tag+' = !{!"llvm.loop.unroll.disable"}\n','')
        clean=lambda t:re.sub('^; shader hash: [0-9a-f]+$','',t,flags=re.M)
        assert clean(now)==clean(old)
    return [h,mode,len(picks),p.stat().st_size,sha(p),sha(Path(str(p)+'.dis'))]
def dump():
    needed=[p for h,m,p in list_inputs() if not Path(str(p)+'.dis').exists()]
    lib=Path.home()/'WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libdxcompiler.dylib'
    if needed:
        with (r/'dump.log').open('a') as log:
            sp.run([root/'msc/artifacts/dump',*needed],env=dict(os.environ,DXC_LIB=str(lib)),stdout=log,stderr=log,check=True)
def verify_dx(mode):
    assert (tree/src.relative/'bitcode.rs').read_text()==code()
    data=[check_dx(h,m,p) for h,m,p in list_inputs()]
    store_table(r/'dis.csv','hash mode hints bytes dxil dxc',data,mode)
    print(len(data),'DXIL listings checked')
def convert(prefix=''):
    script=d/'convert.py'
    text=(root/'msc/scripts/convert.py').read_text()
    for a,b in [('resolve().parents[2]','resolve().parents[3]'),("work=base/'msc/artifacts'","work=base/'msc/artifacts/loop'"),
                ("folder=base/'replay/artifacts'","folder=work")]:
        assert text.count(a)==1
        text=text.replace(a,b)
    script.write_text(text)
    pending=[p.stem for h,m,p in list_inputs(prefix) if not (d/(p.stem+'-typed.original.ll')).exists()]
    if pending:
        with (r/'convert.log').open('a') as log:sp.run([sys.executable,script,*pending],stdout=log,stderr=log,check=True)
def report(phase,prefix=''):
    data=[]
    for h,m,p in list_inputs(prefix):
        check_dx(h,m,p)
        lib=p.with_suffix('.metallib')
        ll=d/(p.stem+'-typed.original.ll')
        raw=ll.read_text()
        same=sha(lib)==sha(file(h,'.metallib'))
        same_ll=sha(ll)==sha(file(h,'-typed.original.ll'))
        if m=='00':assert same and same_ll
        data.append([h,m,int(same),int(same_ll),raw.count('!llvm.loop'),raw.count('llvm.loop.unroll.disable'),raw.count('call void @air.write_texture_3d'),len(raw),sha(lib),sha(ll)])
        if prefix:print(h[:4],*data[-1][1:8])
    if not prefix:store_table(r/'msc.csv','hash mode same_lib same_text attached disables writes bytes lib air',data,phase)
    print('same libraries',sum(x[2] for x in data),'same text',sum(x[3] for x in data),'of',len(data))
if __name__=='__main__':
    cmd=sys.argv[1];prefix=sys.argv[2] if len(sys.argv)>2 else ''
    if cmd=='dump':dump();verify_dx('run')
    else:
        verify_dx('audit')
        if cmd=='convert':convert(prefix)
        report('audit' if cmd=='audit' else 'run',prefix)
