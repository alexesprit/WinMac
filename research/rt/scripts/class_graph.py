"""Read the retained *name inventory*. Profile weight is a separate column.
Use original pre-serialization export from direct/scripts/rt_graph.py.
"""
from family_screen import *
import rt_graph as graph
from types import FunctionType
profile=Path.home()/'Development/other/WinMac/bench-logs/rt-profile-stock-20261214-125816'
cg=fa.parent/'classification';cr=fr.parent/'classification'
for p in (cg,cr):p.mkdir(exist_ok=True)
def inventory():
    text=(profile/'game.log').read_text(errors='replace')
    found={}
    for h,n in re.findall(r'program first seen stage="compute" hash="([0-9a-f]{16})" program=([\w]+)',text):
        assert found.setdefault(h,n)==n
    assert len(found)==2682
    return found
def is_gather(n):return bool(re.fullmatch(r'CS_Gather_Classified_\d+_255b235d',n))
def selected():
    return {h:n for h,n in inventory().items() if re.match(r'CS_.*(?:[cC]lassif|[cC]ompact|TileList|[sS]ort.*[tT]ile)',n)}
def original(h):
    return (direct if h in family else cg)/(h+'.ssa')
def load(h):
    p=Program.__new__(Program)
    ctor=Program.__init__
    fn=FunctionType(ctor.__code__,dict(ctor.__globals__,direct=original(h).parent))
    fn(p,h)
    return p
def export(h,name,mode):
    p=original(h);src=graph.data/(h+'.cdxil')
    assert src.is_file()
    choice=rows[h]['mode'] if h in family else '0'
    log=cr/(h+'.json')
    if mode=='run' and not log.exists():
        cmd=[str(graph.exe),str(src),choice]
        env=dict(STUDY_SSA=str(p),STUDY_DEMAND='0',STUDY_VOTES='0',STUDY_READERS='off',STUDY_SCOPE='off',STUDY_LDS='off')
        if h in family:
            code=0;note='reused'
        else:
            assert not p.exists()
            try:
                z=sp.run(cmd,capture_output=True,env=dict(os.environ,**env),timeout=45,text=True)
                code=z.returncode;note=z.stdout+z.stderr
            except sp.TimeoutExpired:code=-1;note='timeout'
        log.write_text(json.dumps(dict(code=code,note=note,cmd=cmd,env=env,src=sha(src),exe=sha(graph.exe)),indent=2))
    info=json.loads(log.read_text())
    assert info['src']==sha(src) and info['exe']==sha(graph.exe) and info['cmd'][-1]==choice
    kind='Gather' if is_gather(name) else 'candidate'
    cost=rows[h]['profile_ms'] if h in family else ''
    initial=[h,name,kind,cost,choice,info['code']]
    if info['code']:return initial+['']*11
    text=p.read_text()
    channels=Counter(k.split('.')[2] for k in re.findall(r' call (dx\.op\.\S+) ',text))
    tg='x'.join(text.splitlines()[0].split()[1:4])
    return initial+[tg,text.splitlines()[0].split()[4],text.count('\nblock '),channels['groupId'],
            channels['bufferLoad'],channels['bufferStore'],channels['textureStore'],
            sum(v for k,v in channels.items() if 'atomic' in k.lower())+text.count(' atomic '),
            channels['barrier'],sha(p),sha(p.with_suffix('.root'))]
def batch(mode):
    found=selected();assert set(family)<=set(found)
    data=[]
    for h,n in sorted(found.items(),key=lambda q:(not is_gather(q[1]),q[1])):
        result=export(h,n,mode);data.append(result)
        if len(data)%16==0:print(len(data),Counter(q[5] for q in data),flush=True)
    store_table(cr/'graphs.csv','hash name kind prior_ms mode status shape words blocks groupid reads stores images atomics barriers ssa root',data,mode)
    print('all',len(data),Counter((x[2],x[5]) for x in data))
if __name__=='__main__':batch(sys.argv[1])
