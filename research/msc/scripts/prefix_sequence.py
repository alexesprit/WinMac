"""Ordinal observer. Use a real workgroup index, with no new binding."""
from prefix_wcpu import *
import prefix_wemit as wm
revision=base/'sequence-compiler'
compiler=revision/'target/release/examples/vote_emit'
seqdir=dest/'sequence';seqdir.mkdir(exist_ok=True)
def implementation():
    # Preserve the pinned word/fold experiment. Generate the replacement
    # observer in another private copy with the same CFG and sink checks.
    s=(root/'msc/src/prefix_watch.inc').read_text()
    sub=sibling.subst
    i=s.index('        let fold =');j=s.index('        let mut events',i)
    s=s[:i]+'''        assert_eq!(env::var("TRACE_POLICY").as_deref(),Ok("ordinal"));
        let [group]=original.layout.iter().flat_map(|&b|self.blocks[b].body.iter().copied())
            .filter(|&i|original.live[i as usize] && matches!(&self.insts[i as usize].op,
                Op::Call(f,args) if self.funcs[*f as usize].name=="dx.op.groupId.i32" &&
                args.len()==2 && self.int_value(args[1])==Some(0)))
            .map(V::Inst).collect::<Vec<_>>().try_into().unwrap();
        eprintln!("selector {group:?}");
'''+s[j:]
    s=sub(s,'start[0] = Some(seed);','start[0] = Some((seed, self.i32(0)));')
    s=sub(s,'start[b] = Some(self.phi(b, ty));','start[b] = Some((self.phi(b,ty),self.phi(b,ty)));')
    i=s.index('                if let Some((tag, v))');j=s.index('                finish[b]',i)
    s=s[:i]+'''                if let Some((_,v)) = events.remove(&b){
                    let is_this_group=self.cmp(b,32,group,z.1);
                    z.0=self.select(b,is_this_group,v,z.0);
                    let one=self.i32(1);
                    z.1=self.bin(b,Bin::Add,z.1,one);
                }
'''+s[j:]
    i=s.index('                self.set_phi(');j=s.index('\n            }',i)
    s=s[:i]+'''                let pair=start[b].unwrap();
                self.set_phi(pair.0,from.iter().map(|&k|(finish[k].unwrap().0,k)).collect());
                self.set_phi(pair.1,from.iter().map(|&k|(finish[k].unwrap().1,k)).collect());'''+s[j:]
    return sub(s,'let z = finish[b].unwrap();','let z = finish[b].unwrap().0;')
def produce(mode):
    source=revision/pb.relative/'bitcode/opt'
    file=source/'prefix_watch.inc'
    if mode=='run':
        if not revision.exists():shutil.copytree(private,revision,ignore=shutil.ignore_patterns('target'))
        file.write_text(implementation())
        with (seqdir/'build.log').open('w') as fp:
            sp.run(['cargo','build','--offline','--release','-p','winmac-shader','--example','vote_emit'],cwd=revision,stdout=fp,stderr=fp,check=True)
    assert file.read_text()==implementation() and (source/'study_prefix.rs').read_text()==injected()
    print(sha(compiler))
def candidates():
    # This observer is useful only for paths with more than one visit.
    return [q['hash'] for q in table(dest/'host-lit-uneven-1.csv') if int(q['active'])]
def programs_for(policy):
    assert policy=='ordinal'
    return candidates()
def batch_seq(mode,op,prefixes):
    env=dict(vars(wm),private=revision,exe=compiler,subject=programs_for)
    for f in (wm.ids,wm.emit,wm.batch):env[f.__name__]=FunctionType(f.__code__,env)
    return env['batch'](mode,op,'ordinal',prefixes)
if __name__=='__main__':
    if sys.argv[2]=='build':produce(sys.argv[1])
    else:batch_seq(sys.argv[1],sys.argv[2],sys.argv[3:])
