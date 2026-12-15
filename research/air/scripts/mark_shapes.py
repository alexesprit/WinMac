"""Move single components as negative controls. Keep separate equivalent hint-only builds."""
from mark_device import *
patterns.update({'g':(0,0,4,0,0),'d':(0,0,0,-1,0),'j':(0,0,0,0,-20)})
disturb=[k+'01234' for k in 'fgdj']
hints={'once':1,'pair':2,'quad':4,'oct':8}
group=disturb+list(hints)
def annotate(p,n,order=range(5)):
    assert not re.search(r'!llvm\.loop',p.text)
    fresh=max(int(k) for k in re.findall(r'^!(\d+) =',p.text,re.M))+1
    spec='!"llvm.loop.unroll.disable"' if n==1 else f'!"llvm.loop.unroll.count", i32 {n}'
    lines=p.src.copy()
    lines.append(f'!{fresh} = !{{{spec}}}')
    for i,site in enumerate(order):
        cut=p.plans[site]
        ix=p.offset[cut['l'][-1]]
        assert lines[ix].startswith('  br i1 ') and ', label '+cut['head']+', label ' in lines[ix]
        slot=fresh+i+1
        lines[ix]+=f', !llvm.loop !{slot}'
        lines.append(f'!{slot} = distinct !{{!{slot}, !{fresh}}}')
    return '\n'.join(lines)+'\n'
def alternatives(task,which,action,stage=group):
    if action=='build':
        q=Shift(sources[which].with_suffix('.ll').read_text())
        def get(tag):
            if tag in hints:return annotate(q.plan,hints[tag])
            return q(tag)
        data=gen(task,which,stage,get)
        fields='which variant source text library br phi load shl lshr select gep'
        for tag in hints:
            if tag not in stage:continue
            new=path(which,tag).with_suffix('.ll').read_text()
            assert new.count('!llvm.loop !')==5 and new.count('distinct !{')==5
            d=re.sub(r', !llvm.loop !\d+','',strip(new))
            d='\n'.join([u for u in d.splitlines() if not (u.startswith('!') and ('distinct' in u or 'llvm.loop.unroll' in u))])
            assert d.strip()==q.plan.text.strip()
    else:
        assert action=='native'
        data=native(task,which,stage)
        fields='which variant library archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj same_main same_prefix'
    save(logmark/f'{which}-shapes-{action}.csv',fields,data,task)
if __name__=='__main__':
    task,step,*arms=sys.argv[1:]
    if step=='cpu':verify(task,'components',['lit.tag.4','lit.fade.6'],disturb)
    elif step=='gpu':execute(task,'components')
    else:
        for which in arms:alternatives(task,which,step)
