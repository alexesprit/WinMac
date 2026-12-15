"""Private build of the existing PR71 replay. Only the four binding calls change."""
from slot_lighting import *
job=slots/'runner';libs=job/'artifacts';app=libs/'tool';runner=job/'scripts/run.py'
target=app/'target/frame-replay';outdir=log/'runs'
fixtures=['full','center','corner','edge','scattered','empty']
def host(task):
    upstream=replay/'tool'
    if task=='run':
        for d in [runner.parent,app,outdir]:d.mkdir(parents=True,exist_ok=True)
        if not (job/'raw').exists():(job/'raw').symlink_to(outdir,target_is_directory=True)
        if not runner.exists():shutil.copyfile(root/'replay/scripts/run.py',runner)
    assert (job/'raw').resolve()==outdir and sha(runner)==sha(root/'replay/scripts/run.py')
    changes=[];sources=[]
    for f in sorted((upstream/'tools').rglob('*')):
        if not f.is_file():continue
        p=app/f.relative_to(upstream)
        want=f.read_bytes()
        if f.name=='mask-lighting.h':
            anchor=b'        [encoder setBuffer:table offset:0 atIndex:1];'
            assert want.count(anchor)==1
            want=want.replace(anchor,anchor+b'\n        for(int s=0;s<4;s++) [encoder setSamplerState:samplers[s] atIndex:s];')
            changes.append(f)
        if task=='run' and not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(want)
        assert p.read_bytes()==want
        sources.append([str(f.relative_to(upstream)),sha(f),sha(p)])
    assert len(changes)==1
    if task=='run' and not target.exists():
        r=sp.run(['bash',app/'tools/macos/build-local.sh'],capture_output=True)
        (log/'compile.log').write_bytes(r.stdout+r.stderr)
        r.check_returncode()
    for k in fixtures:
        f=replay/(k+'.wmf2');p=libs/f.name
        if task=='run' and not p.exists():shutil.copyfile(f,p)
        assert sha(f)==sha(p)
        sources.append([f.name,sha(f),sha(p)])
    write(log/'host-inputs.csv','path before after',sources,task)
    write(log/'host.csv','base parent second driver',[[sha(upstream/'target/frame-replay'),sha(changes[0]),sha(target),sha(runner)]],task)
    print('runner',sha(target),'inputs',len(sources))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    host(task)
