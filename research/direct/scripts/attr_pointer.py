"""Compare the exact opaque function with only no-op bitcasts and FMF normalized."""
from attr_symbols import *
from difflib import unified_diff
def opaque(p):
    t=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-dis','-','-o','-'],input=unwrap(p.read_bytes())).decode()
    t=name(t)
    t=t[t.index('define void @main('):]
    t=t[:t.index('\n}')+2]
    t=t.replace(fm,'')
    t=re.sub(r' +; preds = [^\n]*','',t)
    cast=re.compile(r'^  %([-\w.$]+) = bitcast (ptr addrspace\(\d+\)) %([-\w.$]+) to \2\n',re.M)
    mapping={k:src for k,typ,src in cast.findall(t)}
    def rep(m):
        x=m[1]
        for _ in range(15):
            if x not in mapping:return '%'+x
            x=mapping[x]
        raise RuntimeError('cast cycle')
    t=re.sub(r'%([-\w.$]+)',rep,cast.sub('',t))
    assert 'opaqueV' not in t
    t=style(t.replace('studyN','opaqueV'))
    return t,len(mapping)
def module_flags(a,b):
    # All other AIR metadata, including argument and kernel metadata, must agree.
    md=lambda s:[x for x in s.splitlines() if x.startswith('!')]
    extra=[x for x in md(b) if x not in md(a)]
    assert len(extra)==7 and all(x.startswith('!llvm.module.flags =') or 'i32 7, !"air.max_' in x for x in extra)
    assert [x for x in md(b) if x not in extra]==md(a)
    dl,=[x for x in b.splitlines() if x.startswith('target datalayout')]
    assert 'target datalayout' not in a
    return dl+'\n'+a+'\n'+'\n'.join(extra)+'\n'
def pointer_panel(task):
    data=[];summary=[]
    for key,geom,l,r in jobs():
        if key.endswith('-msc'):continue
        p=path(key,'neither')
        s=read(l);t=read(p)
        a,n=opaque(l);b,m=opaque(p)
        diff=list(unified_diff(a.splitlines(),b.splitlines(),n=1))
        f=logs/(key+'-opaque.diff')
        if task=='run':f.write_text('\n'.join(diff))
        assert f.read_text()=='\n'.join(diff)
        summary.append([key,n,m,m-n,len(diff),sha(f),sha_bytes(a.encode()),sha_bytes(b.encode())])
        print(key,n,m,m-n,len(diff),flush=True)
        plain=attrs(t)
        first=style(s)
        v=change(first.replace(fm,''),plain)
        extra=module_flags(v,t)
        for tag,src,irt,table in [('unnamed-plain',l,v,plain),('unnamed-meta',l,extra,plain)]:
            data.append(generate(task,key,tag,src,irt,table))
        if key=='resolve':
            # Initially unmatched when adding original declarations back.
            data.append(generate(task,key,'neither-fp',p,change(decorate(t,s),attrs(s)),attrs(s)))
    u.save(logs/'pointer.csv','key variant source lib bc attrs fmf nowrap_exact calls',data,task)
    u.save(logs/'opaque.csv','key old_ptr_casts fork_ptr_casts delta diff_lines diff old_function fork_function',summary,task)
if __name__=='__main__':pointer_panel(sys.argv[1])
