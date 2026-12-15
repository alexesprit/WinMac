"""Compare installed verify-only AIR writers without changing the runtime driver."""
from fc_metal4 import *
home=fc/'versions';raw=logs/'versions'
versions=['32023.922.4','32023.928.1']
def identify(tool):
    text=sp.check_output([tool,'--version'],text=True).splitlines()[0]
    return text.split()[-1]
def tools():
    paths={identify(p):p for p in Path('/var/run/com.apple.security.cryptexd/mnt').glob(
        'com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin/metal-opt')}
    return [paths[k]for k in versions]
def variant(p):return home/(p.stem+'-928.metallib')
def prepare_set(task,ids):
    if task=='run':
        for p in home,raw:p.mkdir(exist_ok=True)
    programs=tools()
    save(raw/'tools.csv','version sha',[[identify(p),sha(p)]for p in programs],task)
    def run(t,data,text):
        cmd=[t,'-passes=verify','-o','-','-']
        if text:cmd.insert(1,'-S')
        v=sp.check_output(cmd,input=data)
        return v if text else lp.word(v)
    results=[]
    files=[fc/'init.metallib',fc/'round.metallib']
    files.extend(filename(h,'msc',d)for h in mx.subset(ids) for d in [0,1])
    for p in files:
        inp=p.with_suffix('.input.ll')
        a,b=[run(t,inp.read_bytes(),False)for t in programs]
        left,right=[s.encode()for s in versions]
        assert a==unwrap(p.read_bytes())
        copies=[run(t,data,True)for data in [a,b] for t in programs]
        assert copies[0]==p.with_suffix('.final.ll').read_bytes()
        q=variant(p)
        assign(task,q,pack(p.read_bytes(),b))
        assign(task,q.with_suffix('.final.ll'),copies[-1])
        offsets=[j for j,(x,y)in enumerate(zip(a,b))if x!=y]
        record=[p.stem,sha(inp),sha(p),sha(q),len(a),len(b),a.count(left),b.count(right),int(a.replace(left,right)==b),
                int(len(set(copies))==1),len(offsets),json.dumps(offsets[:9])]
        results.append(record)
        print(p.stem,*record[4:],flush=True)
    save(raw/'verify.csv','name input old new size0 size1 old_ids new_ids just_version all_text_equal n offset',results,task)
def capture(task,ids):
    data=[]
    for h in mx.subset(ids):
        for diag in range(2):
            p=filename(h,'msc',diag);q=variant(p)
            specialized(task,q,[8,4,1],keys4)
            for b in keys4:
                a=pg.sections(case(p,b));z=pg.sections(case(q,b))
                flags=[int(a[k]==z[k])for k in ['main','prefix','__GPU_METADATA','relocs','obj']]
                data.append([h,diag,b,sha(p),sha(q),sha(case(p,b).with_suffix('.archive')),
                             sha(case(q,b).with_suffix('.archive')),*flags])
    print(len(data),[sum(r[k]for r in data)for k in range(-5,0)])
    save(raw/'components.csv','hash trace key p q old new main preamble meta reloc obj',data,task)
if __name__=='__main__':
    task,phase,*ids=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run' and phase=='capture':held=mx.combo.lock()
    {'prepare':prepare_set,'capture':capture}[phase](task,ids)
