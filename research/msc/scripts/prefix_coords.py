"""Record real mask addresses before changing any workload."""
from prefix_middle import *
def source_text(name,typed=True):
    s=revised(name)
    if typed:
        s=sibling.subst(s,'v={z[b],0,0,1};',r'''if(!grp && slot==89)
                fprintf(stderr,"coord %u %u %u %u\n",lane,k,b,z[b]);
            v={z[b],0,0,1};''')
    s=sibling.subst(s,'U pos=im.address(b,y,z);',r'''U pos=im.address(b,y,z);
                if(!grp && ins.op==OP_tex && slot==89)
                    fprintf(stderr,"coord %u %u %u %u\n",lane,k,pos,im.data[pos][0]);''')
    return sibling.subst(s,'                ++invocations;',r'''                if(!grp && getenv("VALUE_MIN") && ops[ip].k>=atoi(getenv("VALUE_MIN")) &&
                    ops[ip].k<=atoi(getenv("VALUE_MAX")))fprintf(stderr,"value %u %u %u %u\n",lane,ops[ip].k,U(regs[ops[ip].k][lane]),mask);
                ++invocations;''')
def buildtap(mode,typed=True):
    for name in ('walk','walk8'):
        f=base/(name+('-view' if typed else '-coord')+'.cpp')
        if mode=='run':
            f.write_text(source_text(name,typed))
            sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',cpu.home,'-I',cpu.dest,f,'-o',f.with_suffix('')],check=True)
        assert f.read_text()==source_text(name,typed)
def tap(mode,h,case,lo=1,hi=0,typed=True):
    d,rc=explore('audit',h,case)
    exe=base/(('walk8' if sibling.layout(h)==8 else 'walk')+('-view' if typed else '-coord'))
    q=mid/(f'{h[:4]}-{case}-{lo}-{hi}-'+('typed-' if typed else '')+'trace')
    args=[exe,cpu.home/(h+'.ops'),cpu.home/(h+'.slots'),'7','1',q,'0',d/'control']
    env=dict(os.environ,DEEP_CFG=str(d/'input.cfg'),WALK='1')
    for k in ('OWN_INNER','DIM_LANE','MASK_OWN','VALUE_MIN','VALUE_MAX'):env.pop(k,None)
    if lo<=hi:env.update(VALUE_MIN=str(lo),VALUE_MAX=str(hi))
    ids={str(f):sha(f) for f in [*args[:3],args[-1],d/'input.cfg']}
    if mode=='run' and not q.exists():
        q.mkdir()
        with (q/'cpu.log').open('w') as err,(q/'cpu.csv').open('w') as out:
            actual=sp.run(args,env=env,stdout=out,stderr=err,timeout=30).returncode
        (q/'run.json').write_text(json.dumps(dict(inputs=ids,args=list(map(str,args)),status=actual),indent=1))
    assert json.loads((q/'run.json').read_text())==dict(inputs=ids,args=list(map(str,args)),status=rc)
    if not rc:
        for k in ('cpu.csv','ref-290.bin','ref-292.bin','ref-294.bin'):assert sha(q/k)==sha(d/k)
    return q
def collect(mode,h,case,typed=True):
    q=tap(mode,h,case,typed=typed)
    data=nad.lines(q,'coord')
    t=defaultdict(dict)
    for lane,k,addr,x in data:
        t[k].setdefault(lane,[]).append((addr,x))
    summary(mode,'middle/'+h[:4]+'-'+case+('-view' if typed else '-coords'),'lane inst pos word',data)
    for k,work in t.items():
        print(k,len(work),Counter(v for row in work.values() for v in row).most_common(10))
if __name__=='__main__':
    for action in sys.argv[2:]:
        if action=='build':buildtap(sys.argv[1])
        elif action=='image':
            buildtap(sys.argv[1],False)
            collect(sys.argv[1],a_hash,'positive',False)
        else:collect(sys.argv[1],a_hash,action)
