"""Generate the direct LLVM 23 inputs from the same WinMac graph exporters.
No dependency on llvmlite, a prebuilt GPU library, DXIL disassembly, or MSC."""
from writer_case import *
import types, json
assert 'emit' not in sys.modules
legacy=types.ModuleType('emit')
def disabled(*a,**k):raise AssertionError('unexpected legacy bitcode call')
legacy.llvm=None
legacy.library=disabled
sys.modules['emit']=legacy
import module_build as mx, rt_graph as rt, light_graph as light
from rt_air import RT, Light, Backend
tree=out/'from-ssa'
atlas={'mat':mx.ids[0],'hair':light.hashes['hair'],'resolve':'9a6eb0b35e956927',
       'gather':'776d835da5ffa646','sibling':'230256e20bfd61ab'}
def source(task,key,h):
    is_rt=key not in ('mat','hair')
    abi='inline' if key=='mat' else 'indirect'
    program=rt.exe if is_rt else mx.exe
    inp=mx.data/(h+'.cdxil')
    stem=tree/(key+'.ssa')
    opts=dict(STUDY_SSA=str(stem),STUDY_DEMAND='0' if is_rt else '1',STUDY_VOTES='2' if key=='mat' else '0',
              STUDY_READERS='disjoint' if key=='mat' else 'off',STUDY_SCOPE='off',STUDY_LDS='fixed' if key=='mat' else 'off',
              STUDY_LDS_TRACE='1')
    cmd=[program,inp]+([rt.rows[h]['mode']] if is_rt else [])
    if task=='run':
        with (raw/(key+'.frontend')).open('w') as f:
            subprocess.run(cmd,env=dict(os.environ,**opts),stdout=f,stderr=f,check=True)
    original=rt.a/(h+'.ssa') if is_rt else mx.d/('h0-both.ssa' if key=='mat' else 'light-hair-0.ssa')
    assert sha(stem)==sha(original)
    text=stem.read_text()
    if is_rt:
        for ext in ('.layout','.root'):
            assert sha(stem.with_suffix(ext))==sha(original.with_suffix(ext))
        backend=RT(text,stem.with_suffix('.layout').read_text())
        prior=rt.a/(h+'-rt.ll')
    elif key=='mat':
        backend=Backend(text,abi)
        prior=lab/'replay/artifacts/shapes/h0-ssaBR.ll'
    else:
        backend=Light(text)
        prior=mx.d/'light-hair-0.ll'
    ir=backend.render()
    assert 'dx.op' not in ir and '@main(' in ir and 'llvmlite.binding' not in sys.modules
    ll=stem.with_suffix('.ll')
    if task=='run':ll.write_text(ir)
    assert ll.read_text()==ir==prior.read_text()
    mode='abi';tag='source-'+key
    folder=out/(tag+'-'+mode+'2')
    if task=='run' and not (folder/'output.metallib').exists():
        assert compile_one(tag,mode,ll)==[0,0,0,0]
    # The four pilots already used those identical renderings as text.
    assert (folder/'input.bc').read_bytes()==ll.read_bytes()
    assert (folder/'output.bc').read_bytes()==unwrap((folder/'output.metallib').read_bytes())
    assert (raw/(folder.name+'.log')).read_text().endswith('stages [0, 0, 0, 0]\n')
    standalone=ll.with_suffix('.metallib')
    bc=ll.with_suffix('.bc')
    typed=ll.with_suffix('.typed')
    if task=='run':
        subprocess.run([out/'abi/llc','-march=air','-O2','-filetype=obj',ll.relative_to(lab),
                        '-o',standalone],cwd=lab,check=True)
        bc.write_bytes(unwrap(standalone.read_bytes()))
        subprocess.run(['metal-opt','-S',bc,'-o',typed],check=True)
        subprocess.run(['metal-opt','-passes=verify','-disable-output',bc],check=True)
    assert bc.read_bytes()==unwrap(standalone.read_bytes())
    a,b=[p.read_text().splitlines() for p in (typed,folder/'typed.ll')]
    assert a[2:]==b[2:] and all(line.startswith('source_filename = ') for line in (a[1],b[1]))
    return dict(key=key,id=h,command=list(map(str,cmd)),settings=opts,frontend=sha(program),
            original=sha(inp),ssa=sha(stem),rendered=sha(ll),llc=sha(out/'abi/llc'),
            output=sha(standalone),pilot=sha(folder/'output.metallib'),threadgroup=text.splitlines()[0])
if __name__=='__main__':
    task,=sys.argv[1:]
    if task=='run':tree.mkdir(exist_ok=True)
    docs=[]
    for key,h in atlas.items():
        rec=source(task,key,h)
        print(key,rec['threadgroup'],rec['output'][:12],flush=True)
        docs.append(rec)
    p=raw/'from-ssa.json'
    if task=='run':p.write_text(json.dumps(docs,indent=1))
    assert json.loads(p.read_text())==docs
