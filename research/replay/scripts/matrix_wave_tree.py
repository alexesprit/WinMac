"""Trace each half-reduction dependency using WinMac's own symbolic wave simulator."""
from matrix_missing import tree
from matrix_inputs import *
from fc_control import once
def patch(s):
    s=once(s,'let shapes = simulate(&insts[i + 1..end], wave, saved);','''println!("section {block} {i} {end}");
        let shapes = simulate(&insts[i + 1..end], wave, saved);
        let mut info:Vec<_>=shapes.iter().map(|(k,v)| format!("{:?} {:?}",k,v)).collect();
        info.sort();
        for s in info {println!("shape {s}");}''')
    return once(s,'    for (s, m, i, l) in [x, y].into_iter().flatten() {','''    if let (Some((_,_,_,a)),Some((_,_,_,b)))=(x,y) {
        println!("edge {:?} {:016x} {:016x}",op,a,b);
    }
    for (s, m, i, l) in [x, y].into_iter().flatten() {''')
def build(task,tag):
    out=data/tag;dest=raw/tag
    if task=='run':
        for d in out,dest:d.mkdir(exist_ok=True)
    sources=[tree/'Cargo.toml',tree/'Cargo.lock',*sorted((tree/'crates').rglob('*.rs')),*sorted((tree/'crates').rglob('Cargo.toml'))]
    assert all(f.is_file()and not f.is_symlink()for f in sources)
    exe=out/'wave_tree'
    rel=Path('crates/winmac-shader/src/emit')
    assert sha(tree/rel/'wave.rs')==sha(root.parent/rel/'wave.rs')
    edits={rel/'wave.rs':patch((tree/rel/'wave.rs').read_text()),
          rel/'mod.rs':(tree/rel/'mod.rs').read_text()+'''
pub fn inspect_half_sections(p: &crate::ir::Program) {
    for b in 0..p.blocks.len(){
        let _=wave::sections(p,b);
    }
}
''',Path('crates/winmac-shader/examples/wave_tree.rs'):(src/'matrix_wave.rs').read_text()}
    for path,body in edits.items():assign(task,out/path.name,body)
    cmd=['cargo','build','--offline','--locked','--release','-q','-p','winmac-shader','--example','wave_tree']
    if task=='run'and not exe.exists():
        with tempfile.TemporaryDirectory(dir=out)as wd:
            work=Path(wd)
            for f in sources:
                local=work/f.relative_to(tree)
                local.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(f,local)
            for path,body in edits.items():(work/path).write_text(body)
            with (dest/'compile.log').open('x')as log:
                sp.run(cmd,cwd=work,env=dict(os.environ,CARGO_TARGET_DIR=str(work/'target')),
                       stdout=log,stderr=sp.STDOUT,check=True,timeout=300)
            shutil.copy2(work/'target/release/examples/wave_tree',exe)
    manifest=dict(cmd=cmd,compiler=sha(exe),edits={str(p):sha(out/p.name)for p in edits},
        upstream={str(f.relative_to(tree)):sha(f)for f in sources})
    assign(task,dest/'build.json',json.dumps(manifest,indent=2))
    return exe,dest
def inspect(task,tag):
    exe,log=build(task,tag)
    result=[]
    for h in vectors+['a26a38d61f256901']:
        file=reports/'containers'/(h+'.cdxil')
        r=sp.check_output([exe,file])
        assign(task,log/(h+'.log'),r)
        lines=r.decode().splitlines()
        summary=[h,sha(file),lines[0].split()[-1],sum(t.startswith('section ')for t in lines),
                 sum('Half(AddH' in t for t in lines),sum(t.startswith('edge ')for t in lines)]
        print(*summary,flush=True)
        result.append(summary)
    save(log/'trace.csv','hash digest wave sections reductions edges',result,task)
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);inspect(task,tag)
