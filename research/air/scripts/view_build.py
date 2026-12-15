"""Fold only the proven branch edge in the selected fixture, then clean both variants."""
from view_inputs import *
def file(h,stage,scope):
    return source(h,stage)[0] if scope=='orig' else stems(h)[0]/(stage+'-'+scope+'.metallib')
def apply(t,items,integer=True):
    edits={}
    for (k,l,r),test,op,mode,where,i,elem in items:
        old='  br i1 '+k+', label '+l+', label '+r
        new='  br i1 '+str((test=='slt')==integer).lower()+', label '+l+', label '+r
        assert old not in edits
        edits[old]=new
    lines=t.splitlines(keepends=True)
    left=set(edits)
    for i,line in enumerate(lines):
        if line.rstrip('\n') in edits:
            key=line.rstrip('\n')
            assert key in left
            left.remove(key);lines[i]=edits[key]+'\n'
    assert not left
    return ''.join(lines)
def emit_apple(task,orig,modified,p,r):
    if task=='run' and not p.exists():
        cmd=[lp.metal(),'-passes=function(simplifycfg,dce),verify','-o','-','-']
        z=sp.run(cmd,input=modified.encode(),capture_output=True)
        (r/(p.stem+'.verify')).write_bytes(z.stderr)
        if z.returncode:print(z.stderr[-350:])
        z.check_returncode()
        bc=lp.word(z.stdout)
        p.with_suffix('.ll').write_text(lp.typed(bc))
        p.write_bytes(lp.pack(orig,bc))
    b=p.read_bytes()
    assert lp.pack(orig,lp.unwrap(b))==b
    assert p.with_suffix('.ll').read_text()==lp.typed(lp.unwrap(b))
def detail(t):
    calls=lp.edges(t)
    p='air.read_texture_buffer_1d.'
    q='air.write_texture_buffer_1d.'
    return [calls[v+k] for v in (p,q) for k in ('v4f32','s.v4i32')]+[
         calls['air.fence_texture_buffer_1d'],calls['air.wg.barrier'],t.count('\n  br i1 '),
         t.count(' = load '),t.count('\n  store ')]
fields='fr ir fw iw fence barrier cond load store'
def build(task,h,modes):
    a,r=stems(h)
    data=[]
    for stage in compilers:
        orig,ll=source(h,stage)
        t=ll.read_text()
        before=detail(t)
        for mode in modes:
            assert mode in ('clean','all','write','read')
            items=[] if mode=='clean' else choose(h,t,mode)
            out=file(h,stage,mode)
            inp=out.with_suffix('.input.ll')
            trial=apply(t,items)
            if task=='run' and not inp.exists():inp.write_text(trial)
            assert inp.read_text()==trial
            if stage=='msc':emit_apple(task,orig.read_bytes(),trial,out,r)
            else:
                y=root/'air/scripts'
                sp.run([y/'py',y/'view_direct.py',task,orig,ll,inp,out],check=True)
            u=out.with_suffix('.ll').read_text()
            after=detail(u)
            print(h[:4],stage,mode,len(items),before,after,flush=True)
            data.append([stage,mode,len(items),sha(orig),sha(inp),sha(out),sha(out.with_suffix('.ll')),*before,*after])
            assert after[:6]==[before[0]-sum(i[2]=='read' for i in items),before[1],
                 before[2]-sum(i[2]=='write' for i in items),*before[3:6]]
    write(r/('build-'+'-'.join(modes)+'.csv'),'stage mode changes parent input lib text '+' '.join('was_'+k for k in fields.split())+' '+fields,data,task)
if __name__=='__main__':
    task,subset,*modes=sys.argv[1:];assert task in ('run','audit') and modes
    for h in target_set(subset):build(task,h,modes)
