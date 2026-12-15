"""Investigate one missed case, constant-masked GFX10 shifts, separately from the original scan."""
import demand_census as scan
from demand_build import full,relative,edit,tree as probetree,root,sp,shutil,os,sys
import csv
directory=scan.a/'masked'
def build():
    shutil.copytree(scan.a/'demand-match',directory,dirs_exist_ok=True,ignore=shutil.ignore_patterns('target'))
    path=directory/relative
    module=path/'bitcode/demand.rs'
    s=module.read_text().replace('self.int_value(*b) == Some(16)','self.masked_constant(*b) == Some(16)').replace('let constant = self.int_value(other);','let constant = self.masked_constant(other);')
    s=s.replace('impl Module {','''impl Module {
    // An immediate guest shift is masked to five bits before the shift.
    fn masked_constant(&self, v:V)->Option<i64>{
        if let Some(n)=self.int_value(v){return Some(n)}
        let V::Inst(i)=v else{return None};
        let inst=&self.insts[i as usize];
        if !matches!(self.types[inst.ty.0 as usize],TypeDef::Int(32)){return None}
        match inst.op{
            Op::Bin(Bin::And,a,b)=>Some(self.int_value(a)? & self.int_value(b)?),
            _=>None
        }
    }''')
    assert s.count('self.masked_constant')==3
    module.write_text(s)
    shutil.copyfile(probetree/relative/'f16_host_tests.rs',path/'f16_host_tests.rs')
    shutil.copyfile(root/'direct/src/air_backend.rs',path.parents[1]/'air_backend.rs')
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','compose_probes','--','--nocapture'],
           cwd=directory,env=dict(os.environ,COMPOSE_VARIANT='masked',COMPOSE_OUT=str(full),STUDY_DEMAND='1'),check=True)
    for p in sorted(full.glob('probe_*.masked.dxil')):
        print(p.name,p.stat().st_size,'changed',p.read_bytes()!=p.with_name(p.name.replace('.masked.','.demand.')).read_bytes(),flush=True)
    sp.run(['cargo','build','--release','-q','--offline','-p','winmac-shader','--example','vote_emit'],cwd=directory,check=True)
def scan_remaining():
    scan.tree=directory
    scan.exe=directory/'target/release/examples/vote_emit'
    out=scan.r/'masked.csv'
    done={r['hash'] for r in csv.DictReader(out.open())} if out.exists() else set()
    with out.open('a') as fp:
        w=csv.writer(fp)
        if not fp.tell():w.writerow('hash signed previous masked before_bytes after_bytes'.split())
        for row in csv.DictReader((scan.r/'demand-count.csv').open()):
            h=row['hash']
            if row['removed']==row['signed'] or h in done:continue
            *_,signed,removed,size=scan.measure(h)
            assert signed==int(row['signed']) and removed>=int(row['removed'])
            w.writerow([h,signed,row['removed'],removed,row['bytes'],size]);fp.flush()
            if removed!=int(row['removed']):print(h,row['removed'],removed,flush=True)
if __name__=='__main__':
    if '--build' in sys.argv:build()
    scan_remaining()
