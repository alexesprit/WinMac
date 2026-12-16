"""Normal-value rounding witnesses across real extents with original PR capture adapter."""
from matrix_components import *
import matrix_fused as mf
profiles={'dry':(10,11),'normal':tuple(range(10,16)),'special':(5,6,13,27,35,43)}
normal_choices=['sg16','sg32','mp16','mp32','mpt16','mxo08','mxn08','sgo08','sgn08','mpw16','mpe16']
def initializer(stress=True):
    # Insert into the independent C reference source and the replay host.
    hook='    NSData *savedB = test'
    return once(fixture_host(stress),hook,(src/'matrix_normals.inc').read_text()+hook)
def views(text,fmt):
    opts={'F':'Float','I':'Uint','S':'Sint'}
    value={'F':'0','I':'0x80000000u','S':'0xc0000000u'}
    # Make heap flags explicit at the ordinary nonzero root offset.
    s=once(text,'    H *A = a.contents, *B = b.contents;',f'''
    uint32_t flag={value[fmt]}|(h==1?2:8);
    memcpy((uint32_t*)dummy.contents+slot,(uint32_t[]){{flag,flag,flag,4}},16);
    H *A = a.contents, *B = b.contents;''')
    for prefix in ['MTLPixelFormatR16','MTLPixelFormatRGBA16']:
        s=once(s,prefix+'Float',prefix+opts[fmt])
    return s
def normal_study(task,tag,kind,fmt,split):
    locations(task)
    name=kind+tag+fmt+('Alt' if split else 'Base')
    spec=profiles[kind]
    variants=normal_choices if kind!='special' else normal_choices[5:]
    keys=['current','fp16',*variants]
    base=fixture_host if kind=='special' else initializer
    ht=wide_grid(views(base(True),fmt),variants,False)
    def get_runner(t,v,text):return host(t,name+'Host',ht)
    def specification(label):
        inputs,_=cases('pilot' if kind=='dry' else 'stress')
        return inputs,dict(modes=spec,chains=(1,3) if kind!='dry' else (1,),split=split)
    generate=adapt(mf.oracle,fixture_host=base)
    build=adapt(mf.benchmark,oracle=generate)
    dst=tag+('Edge' if kind=='special' else 'Oracle')
    host(task,name+'Host',ht)
    build(task,dst)
    link(task,'co1',name,variants)
    adapter=adapt(setup,cases=specification,host=get_runner)
    adapt(check,setup=adapter)(task,'co1',name,keys)
    adapt(mf.examine,benchmark=build)(task,dst,name)
    if kind!='special':
        assert ' special=0 'in (raw/dst/(name+'.counts')).read_text()
    results=rows(raw/dst/(name+'.csv'))
    table=[]
    for v in keys:
        for mode in spec:
            sel=[q for q in results if q['key']==v and int(q['mode'])==mode]
            acc=lambda k:sum(int(r[k])for r in sel)
            table.append([v,mode,len(sel),acc('words'),acc('vs_current'),acc('fused'),acc('nans'),acc('zeros')])
    save(raw/dst/(name+'-modes.csv'),'key mode arrays words vs_current vs_fused nan_vs_fused zero_vs_fused',table,task)
if __name__=='__main__':
    task,tag,kind,fmt,split=sys.argv[1:]
    normal_study(task,tag,kind,fmt,bool(int(split)))
