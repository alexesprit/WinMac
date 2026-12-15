"""Exact half-ballot CSE at the WinMac emitter, built outside the runtime."""
from lds_build import a,r,root,tree as base,relative,edit,sha,data,Path,sys,os,shutil,sp
import re,csv
tree=a/'study-reuse'
exe=tree/'target/release/examples/vote_emit'
libs=root/'replay/artifacts'
h='0a5ecfee6b79e13b'
def sub(file,start,end,replace):
    text=file.read_text()
    pos=text.index(start)
    edit(file,text[pos:text.index(end,pos)],replace)
def install():
    where=tree/relative
    # Reset only the three disposable compiler sources from the preceding milestone.
    if not where.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    f=where/'lower/exchange.rs'
    l=where/'lower.rs'
    main=tree/'crates/winmac-shader/examples/vote_emit.rs'
    for dest in (f,l,main):
        shutil.copyfile(base/dest.relative_to(tree),dest)
    edit(main,'wide_loads:true,','wide_loads:true, halves_fast_first:env::var("STUDY_FAST").as_deref()==Ok("1"),')
    edit(f,'    lockstep_slots: Option<V>,','''    lockstep_slots: Option<V>,
    reused: std::collections::BTreeMap<(usize,V),((V,V),bool)>,''')
    sub(f,'''        let bit = self.boolean(m, c).ok()?;
        let i32t = self.s.t.i32;
        let four = self.s.m.named_struct''','        // The lowest set bit','''        let bit = self.boolean(m, c).ok()?;
        let (lo, hi) = self.study_ballot(c, bit);
''')
    hook='    /// The console wave\'s ballot from a half\'s 32 bits'
    edit(f,hook,(root/'msc/src/reuse.inc').read_text()+'\n'+hook)
    edit(f,'        let ballot = |l: &mut Self, bit: V| -> V {','''        let mut inputs = Vec::new();
        let mut ballot = |l: &mut Self, bit: V| -> V {
            inputs.push(bit);''')
    hook='                combined = self.s.m.bin(c, Bin::Or, combined, v);'
    edit(f,hook,'''                // Excludes lane-zero and composite two-ballot branch conditions.
                if let [bit] = inputs.as_slice() {
                    if self.allow_reuse(true) && w == 1 && host_waves == 2 {
                        self.exchange.reused.entry((c,*bit)).or_insert(((combined,v),true));
                    }
                }
'''+hook)
    hook='''                    Some(_) => self.ballot_across_halves(bit, at)?,
                    None => {'''
    edit(l,hook,'''                    Some(_) => self.ballot_across_halves(bit, at)?,
                    None if exact => self.study_ballot(at,bit),
                    None => {''')
    edit(l,'''                        if exact {
                            self.exchanged_ballot(at, low_word)
                        } else if single_half''','''                        if single_half''')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def emit(key,dest,mode='both',votes=2,fast=False,readers=False):
    env=dict(os.environ,STUDY_DEMAND='1',STUDY_REUSE=mode,STUDY_VOTES=str(votes),STUDY_FAST=str(int(fast)),
        STUDY_READERS='disjoint' if readers else 'off',STUDY_SCOPE='off',STUDY_LDS='off')
    run=sp.run([exe,data/(key+'.cdxil'),dest],capture_output=True,env=env,timeout=120)
    if run.returncode:raise ValueError(run.stderr.decode()[-1200:])
    return run.stderr.decode()
cases={'hair-r2':('both',2,False),'hair-r0':('both',0,False),'hair-rp':('private',2,False),
       'hair-f2':('off',2,True),'hair-fr':('both',2,True)}
def prepare():
    for votes in (0,2):
        tmp=tree/'test.dxil'
        emit(h,tmp,'off',votes)
        assert sha(tmp)==sha(libs/f'hair-v{votes}.dxil')
    for name,args in cases.items():
        path=libs/(name+'.dxil')
        log=emit(h,path,*args)
        (r/(name+'.log')).write_text(log)
        print(name,path.stat().st_size,sha(path)[:12],log.count('repeat '),log.count(' lock\n'))
def convert():sp.run([sys.executable,root/'msc/scripts/convert.py',*cases],check=True)
if __name__=='__main__':
    for action in sys.argv[1:]:
        assert action in ('install','prepare','convert')
        globals()[action]()
