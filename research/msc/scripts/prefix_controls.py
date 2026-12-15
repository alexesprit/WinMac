"""Repeat unchanged outputs with the final matcher and split sites by a fixed CPU trace."""
from prefix_panel import *
from prefix_host import old,compile_ops,exercise
import prefix_proof as proof
import prefix_build as pb
import tempfile
traces=log/'guards'
traces.mkdir(exist_ok=True)
def recheck(mode):
    out=[];neg=Counter()
    binary_id=sha(binary)
    for name in selected():
        h=name[:16]
        if mode=='run':
            with tempfile.TemporaryDirectory(dir=art) as temp:
                def output(h,m,o):
                    assert not o
                    return Path(temp)/(h+'-'+m+'.dxil'),traces/(h+'-'+m+'.log')
                test=FunctionType(pb.invoke.__code__,dict(vars(pb),names=output))
                for policy in ['checks','all']:
                    lib,op,same=test(h,policy,False,True,None)
                    assert same==(policy=='checks')
                    prior=names(h,'all',False)[0]
                    if not same:
                        for ext in ('.dxil','.ssa'):assert sha(lib.with_suffix(ext))==sha(prior.with_suffix(ext))
                    (traces/(lib.stem+'.sha')).write_text(' '.join([sha(lib),sha(lib.with_suffix('.ssa')),binary_id])+'\n')
        def control(k):
            src=traces/(h+'-'+k+'.log')
            report=src.with_suffix('.sha').read_text().split()
            want=names(h,'all',False)[0]
            assert report[:2]==([sha(want),sha(want.with_suffix('.ssa'))] if k=='all' else [sha(file(h,'.dxil')),sha(direct/(h+'.ssa'))])
            return src.read_text(),report
        original,ref=control('checks')
        current,rebuilt=control('all')
        assert ref[-1]==rebuilt[-1] and current==names(h,'all',False)[1].read_text()
        refusals=re.findall(r'^refused (\d+) (\S+)$',original,re.M)
        entries=re.findall(r'^candidate (\d+) \w+ (\d) \d+$',current,re.M)
        assert Counter(b for b,_ in refusals)=={b:13+5*int(load) for b,load in entries}
        neg.update(reason for _,reason in refusals)
        out.append([h,len(entries),len(refusals),*ref[:2],*rebuilt])
    record(mode,'checks','hash sites refused baseline ssa transformed newssa compiler',out)
    print(len(out),sum(neg.values()),neg)
modes=['visited','dormant']
def chosen():
    old.prepare('uneven',1)
    # Every trial uses this fixed stock trace. Other inputs only validate it.
    p=old.where_early('uneven',1,'stock')/'cpu.csv'
    counts={int(z['block']):int(z['hits']) for z in table(p)}
    labels=[int(row['block'][1:]) for row in table(root/'rt/raw/coeff/sites.csv') if row['stage']=='ssa' and row['program']==focus]
    result={key:[k for k in labels if bool(counts[k])==(key=='visited')] for key in modes}
    assert [len(result[k]) for k in modes]==[2,3]
    for key in old.legal:
        other=old.where_early(key,256,'stock')/'cpu.csv'
        assert all(not int(z['hits']) for z in table(other) if int(z['block']) in result['dormant'])
    return result,sha(p)
def keys():
    return [names(focus,k,o)[0].stem for k in modes for o in [False,True]]
def profile(mode):
    profile,trained=chosen()
    records=[]
    for k in modes:
        pick=profile[k]
        for owner in (False,True):
            base=names(focus,'off',owner)[0].with_suffix('.ssa')
            assert invoke(focus,'off',owner,False)[2]
            lib,op,same=invoke(focus,k,owner,mode=='run',pick)
            assert not same and len(re.findall(r'^candidate ',op.read_text(),re.M))==5
            check=proof.audit(focus,owner,k,pick)
            if mode=='run':compile_ops(lib.stem)
            print(k,owner,pick,*check[:5],flush=True)
            records.append([*check,','.join(map(str,pick)),trained,sha(base),sha(lib),sha(lib.with_suffix('.ops'))])
    record(mode,'profile','name candidates selected blocks unchanged ssa pick trace parent dxil ops',records)
def host(mode,n):
    for k in old.legal:
        old.prepare(k,n)
        items=[exercise(mode,name,k,n) for name in keys()]
        assert len({z[3] for z in items})==1
        print(k,n,len(items),items[0][3][:14],flush=True)
if __name__=='__main__':
    mode,action=sys.argv[1:3]
    assert mode in ['run','audit']
    if action=='checks':recheck(mode)
    elif action=='profile':profile(mode)
    elif action=='host':host(mode,int(sys.argv[3]))
    elif action in ('msc','direct') and mode=='run':generate(action,keys())
    else:raise ValueError(action)
