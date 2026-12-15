"""PR58 conversion and direct AIR over the same WinMac module, rooted and exported together."""
from sign_matrix import *
import view_combo as combo
from view_build import detail
from types import FunctionType
def stem(h,prefix,mode='both'):
    return h+'-'+prefix+'-key-'+mode
def library(h,stage,prefix,mode='both'):
    return art/(stem(h,prefix,mode)+('' if stage=='msc' else '-rt')+'.metallib')
def original(h,stage,prefix):
    return combo.file(h,stage,'orig') if prefix=='off' else combo.prefixed(h,stage,'orig')
def air_edit(h,stage,prefix):
    return combo.file(h,stage,'all') if prefix=='off' else combo.prefixed(h,stage,'all')
def route(task,stage,keys):
    if stage=='msc':
        text=(root/'msc/scripts/convert.py').read_text()
        for a,b in [("parents[2]","parents[3]"),("work=base/'msc/artifacts'","work=base/'msc/artifacts/view'"),
                    ("folder=base/'replay/artifacts'","folder=work")]:
            assert text.count(a)==1
            text=text.replace(a,b)
        tool=art/'convert.py'
        if task=='run' and not tool.exists():tool.write_text(text)
        assert tool.read_text()==text
        cmd=[sys.executable,tool]
    elif stage=='direct':cmd=[root/'air/scripts/py',root/'msc/scripts/sign_direct.py']
    else:raise ValueError(stage)
    if task=='run':
        todo=[k for k in keys if not (art/(k+('-typed.original.ll' if stage=='msc' else '-rt.metallib'))).exists()]
        for i in range(0,len(todo),8):
            sp.run([*cmd,*todo[i:i+8]],check=True)
    for key in keys:
        lib=art/(key+('' if stage=='msc'else'-rt')+'.metallib')
        assert lib.read_bytes().startswith(b'MTLB')
        print(stage,key,lib.stat().st_size,sha(lib)[:12],flush=True)
def verify(task,h,prefix,mode):
    key=stem(h,prefix,mode)
    dx=art/(key+'.dxil')
    dis=art/(key+'.dxil.dis')
    t=dis.read_text()
    n=[len(re.findall(r'call [^@\n]*@dx\.op\.buffer'+op+r'\.'+ty+r'\(',t))
       for op in ('Load','Store') for ty in ('f32','i32')]
    assert n==calls(dx),(n,calls(dx))
    by=[]
    for stage in compilers:
        p=library(h,stage,prefix,mode)
        text=art/(key+('-typed.original.ll'if stage=='msc'else'-rt-final.ll'))
        stats=detail(text.read_text())
        assert stats[:4]==n,(n,stats)
        exact=-1;cmp=-1
        if mode=='both':
            air=air_edit(h,stage,prefix)
            cmp=int(stats==detail(air.with_suffix('.ll').read_text()))
            exact=int(sha(p)==sha(air))
        print(h[:4],prefix,mode,stage,stats,cmp,exact,flush=True)
        by.append([stage,sha(dx),sha(dis),sha(p),sha(text),*stats,cmp,exact])
    write(logs/(key+'-ir.csv'),'stage dxil dump lib ir fr irs fw iw fence bar branch loads stores stats_equal lib_equal',by,task)
def archive(task,h,prefix,mode):
    data=[]
    fn=FunctionType(lp.ac.archive.__code__,dict(vars(lp.ac),logs=logs))
    for stage in compilers:
        p=library(h,stage,prefix,mode)
        info=fn(task,p,['32','1','1'])
        z=combo.ed.info(p)
        parent=combo.ed.info(original(h,stage,prefix))
        y=combo.ed.info(air_edit(h,stage,prefix))
        comparisons=[int(z[k]==y[k]) for k in ('main','prefix','__GPU_METADATA','relocs')]
        print(h[:4],prefix,mode,stage,info[4:7],comparisons,'delta',len(z['main'])-len(parent['main']),flush=True)
        data.append([stage,sha(p),*info,*comparisons,len(z['main'])-len(parent['main']),len(z['main'])-len(y['main'])])
    write(logs/(stem(h,prefix,mode)+'-native.csv'),
        'stage lib archive simd tg main bytes f0 f14 pre prefix relocs obj same_main same_pre same_md same_reloc delta_orig delta_air',data,task)
if __name__=='__main__':
    task,phase,subset,mode,*prefixes=sys.argv[1:]
    assert task in ('run','audit') and prefixes and set(prefixes)<=set(['off','all'])
    assert mode in ('both','read','write')
    if phase=='native' and task=='run':held=combo.lock()
    if phase in compilers:route(task,phase,[stem(h,b,mode)for h in target_set(subset)for b in prefixes])
    else:
        assert phase in ('verify','native')
        for h in target_set(subset):
            for b in prefixes:(verify if phase=='verify' else archive)(task,h,b,mode)
