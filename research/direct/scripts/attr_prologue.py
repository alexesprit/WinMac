"""Isolate loop strength reduction from AIR-specific passes and serialization."""
from attr_native import *
def builds(task):
    data=[];passes=[]
    for key,geom,l,r in jobs():
        is_msc=key.endswith('-msc')
        name=key.split('-')[0]
        if is_msc:
            src=r.parent/'input.bc'
            assert src.read_bytes()==unwrap(l.read_bytes())
        elif name in ('mat','hair'):
            src=r.parent/'input.bc'
            assert src.read_bytes()==(out/'from-ssa'/(key+'.ll')).read_bytes()
        else:
            src=(out/'from-ssa'/(key+'.ll')).relative_to(lab)
        tool=out/('explicit' if name in ('mat','hair') else 'abi')/'llc'
        target=read(r)
        seen={}
        for arm,opts in [('base',['-O2']),('nolsr',['-O2','-disable-lsr']),('o0',['-O0'])]:
            p=path(key,'loop-'+arm)
            log=logs/(key+'-'+arm+'.passes')
            pre=p.with_suffix('.pre')
            if task=='run' and not p.exists():
                cmd=[tool,'-march=air',*opts,'-debug-pass=Executions','-filetype=obj',src,'-o',p]
                with log.open('w') as f:
                    print(shlex.join(map(str,cmd)),file=f,flush=True)
                    subprocess.run(cmd,env=dict(os.environ,METAL_DUMP_PREWRITE=str(pre)),cwd=lab,
                                   stdout=f,stderr=subprocess.STDOUT,check=True)
                    subprocess.run(['metal-opt','-passes=verify','-disable-output','-'],input=unwrap(p.read_bytes()),
                                   stdout=f,stderr=subprocess.STDOUT,check=True)
                    print('sources',sha(tool),sha(lab/src),'pre',sha(pre),'lib',sha(p),file=f)
            records=log.read_text()
            assert records.splitlines()[-1]==' '.join(['sources',sha(tool),sha(lab/src),'pre',sha(pre),'lib',sha(p)])
            mods=Counter(re.findall(r"Made Modification '([^']+)' on",records))
            for k,n in mods.items():passes.append([key,arm,k,n])
            s=read(p)
            if arm=='base':
                assert target==s,key
            assert calls(target)==calls(s)
            # The typed reader presents the same symbol names for both routes.
            match=seen.setdefault(sha_bytes(unwrap(p.read_bytes())),arm)
            fields='icmp and or select br phi getelementptr shl lshr bitcast add mul'.split()
            counts=Counter(re.findall(r'^\s+(?:%[^= ]+ = )?([a-z]+) ',s,re.M))
            data.append([key,p.stem,sha(p),sha(log),sha(pre),sha_bytes(unwrap(p.read_bytes())),match,
                         mods['Loop Strength Reduction'],*[counts[k] for k in fields]])
            print(key,arm,*data[-1][6:14],flush=True)
    u.save(logs/'loop-all.csv','key variant lib log pre bc match lsr '+' '.join(fields),data,task)
    u.save(logs/'loop-passes.csv','key arm pass count',passes,task)
    u.save(logs/'loop.csv','key variant lib',[r[:3] for r in data if r[1]=='loop-'+r[6] and r[6]!='base'],task)
if __name__=='__main__':builds(sys.argv[1])
