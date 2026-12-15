"""Test actual sign-key admission on both observed snapshots and nonexecuting controls."""
from sign_build import *
from collections import Counter
def snapshot(task,h):
    guard('audit',h)
    table=rows(stems(h)[1]/'views.csv')
    lines={}
    for x in table:
        key=x['case'],int(x['groups'])
        if key not in lines:lines[key]=({4:int(x['root4'])*32,5:int(x['root5'])*32},{})
        lines[key][1][int(x['slot'])]=int(x['tag'])
    roots,words=next(iter(lines.values()))
    assert len(lines)==6 and all(snapshot==(roots,words)for snapshot in lines.values())
    return roots,words
def encode(roots,words):
    return 'stable-view-snapshot-v1\n'+''.join(f'{name} {i} {k}\n' for name,d in [('root',roots),('word',words)] for i,k in sorted(d.items()))
def store(task,h,tag,text):
    path=logs/(h+'-'+tag+'.snapshot')
    if task=='run' and not path.exists():path.write_text(text)
    assert path.read_text()==text
    return path
def expected(h,mode):
    return Counter((v['op'],int(v['root']),int(v['bias'])) for v in rows(stems(h)[1]/'matches.csv')
                   if v['stage']=='msc' and mode in ('both','inspect',v['op']))
def calls(p):
    s=p.with_suffix('.ssa').read_text()
    return [s.count(' call dx.op.buffer'+op+'.'+ty+' ')for op in ('Load','Store')for ty in ('f32','i32')]
def check(task,h,prefix,mode,build,use,tag,fallback=False,float_arm=False):
    file,t,hits,summary,same=emit(task,h,mode,prefix,build,use,tag)
    want=expected(h,mode)
    actual=Counter((op,root,bias) for _,op,root,bias in hits)
    assert want==actual,(h,mode,want-actual,actual-want)
    keys={(root,bias):int(not float_arm) for _,root,bias in want}
    allsites=sum(expected(h,'both').values())
    assert summary==[(allsites,len(hits),len(keys))]
    assert ('view fallback' in t)==fallback
    assert same==(mode=='inspect' or fallback)
    before=calls(parent(h,prefix)[1]);now=calls(file)
    expected_after=before[:]
    if not same:
        choices={(int(a),int(b)):int(c)for a,b,c in re.findall(r'^view key (\d+) (-?\d+) ([01])$',t,re.M)}
        assert choices==keys
        for _,kind,_,_ in hits:
            expected_after[2*int(kind=='write')+int(float_arm)]-=1
        assert 'view changed '+str(len(hits))+'\n' in t
    assert expected_after==now,(h,expected_after,now)
    return [h,prefix,mode,tag,len(hits),len(keys),int(same),file.stat().st_size,*before,*now,sha(file),sha(file.with_suffix('.ssa'))]
header='hash prefix mode tag matched keys unchanged bytes old_fr old_ir old_fw old_iw fr ir fw iw dxil ssa'
def variants(task,h,prefix):
    roots,words=snapshot(task,h)
    actual=store(task,h,'actual',encode(roots,words))
    data=[]
    for mode in ('inspect','read','write','both'):
        data.append(check(task,h,prefix,mode,actual,actual,'key-'+mode))
    write(logs/(h+'-'+prefix+'-variants.csv'),header,data,task)
def negative(task,h):
    roots,words=snapshot(task,h)
    actual=store(task,h,'actual',encode(roots,words))
    used={(roots[k]+b)>>5 for _,k,b in expected(h,'both')}
    u=min(used);other,=words.keys()-used
    copy=lambda slot,delta:{**words,slot:words[slot]^delta}
    failed={
        'used-absent':encode(roots,{k:v for k,v in words.items() if k!=u}),
        'sign-flip':encode(roots,copy(u,1<<31)),
        'changed-root':encode({**roots,4:roots[4]+32},words),
        'missing-root':encode({5:roots[5]},words),
        'overflow':encode({**roots,5:0xffffffff},words),
        'saturate':encode({**roots,5:2097151*32},words),
        'duplicate':encode(roots,words)+f'word {u} {words[u]}\n',
        'unstable':encode(roots,words).replace('stable-','unstable-'),
    }
    kept={
        'unused':encode(roots,copy(other,1<<31)),
        'low-bits':encode(roots,copy(u,0x7fffffff)),
        'rebase':encode({k:v+32*1000 for k,v in roots.items()},{k+1000:v for k,v in words.items()})}
    base=art/(h+'-off-key-both.dxil')
    data=[]
    for tag,text in {**failed,**kept}.items():
        path=store(task,h,tag,text)
        data.append(check(task,h,'off','both',actual,path,tag,tag in failed))
        if tag in kept:assert data[-1][-2:]==[sha(base),sha(base.with_suffix('.ssa'))]
    data.append(check(task,h,'off','both',None,actual,'no-build',True))
    data.append(check(task,h,'off','both',actual,None,'no-use',True))
    data.append(check(task,h,'off','both',logs/(h+'-used-absent.snapshot'),actual,'unknown-build',True))
    float_key=store(task,h,'float',encode(roots,{k:0 for k in words}))
    data.append(check(task,h,'off','both',float_key,float_key,'float',False,True))
    write(logs/(h+'-guards.csv'),header,data,task)
if __name__=='__main__':
    task,action,which,*args=sys.argv[1:];assert task in ('run','audit')
    for h in target_set(which):
        if action=='variants':
            for prefix in args:variants(task,h,prefix)
        elif action=='negative':negative(task,h)
        else:raise ValueError(action)
