"""A separate WinMac serializer. Only metadata records differ from stock."""
import sys,re,csv,os,shutil,subprocess as sp,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/d/'scripts') for d in ['rt','direct']]
import ssa_build as src
from family_device import family,store_table
from series import file,sha
d=root/'msc/artifacts/loop';r=root/'msc/raw/loop'
for p in (d,r):p.mkdir(exist_ok=True)
tree=d/'compiler'
exe=tree/'target/release/examples/vote_emit'
def code():
    b=(src.tree/src.relative/'bitcode.rs').read_text()
    def before(text,insert):
        nonlocal b
        assert b.count(text)==1,text
        b=b.replace(text,insert+'\n'+text)
    before('        for (name, nodes) in &self.named {',r'''        // The DXC listing numbers all instructions including void and branch records.
        let loops: Vec<u64> = std::env::var("STUDY_LOOP").unwrap_or_default()
            .split_ascii_whitespace().map(|x| x.parse().unwrap()).collect();
        let base_md = self.mds.len() as u64;
        if !loops.is_empty() {
            w.record(1, &chars("llvm.loop.unroll.disable"));
            w.record(3, &[base_md+1]);
            for i in 0..loops.len() as u64 {
                // Encoded node operands are incremented by one, allowing null.
                w.record(5, &[base_md+i+3, base_md+2]);
            }
        }''')
    before('        w.exit();\n\n        w.enter(VALUE_SYMTAB_BLOCK, 4);',r'''        if !loops.is_empty() {
            let mut kind = vec![14u64];
            kind.extend(chars("llvm.loop"));
            w.record(6, &kind);
        }''')
    before('        w.exit();\n        w.exit();\n        let bytes=w.finish()',r'''        if !loops.is_empty() {
            w.enter(16, 3);
            for (i, inst) in loops.iter().enumerate() {
                w.record(11, &[*inst,14,base_md+2+i as u64]);
            }
            w.exit();
        }''')
    return b
def build():
    if not tree.exists():shutil.copytree(src.tree,tree,ignore=shutil.ignore_patterns('target','*.dxil','*.root','*.cdxil','*.layout'))
    (tree/src.relative/'bitcode.rs').write_text(code())
    with (r/'build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def dis(h):return file(h,'.dxil.dis').read_text()
def body(text):return text.split('define void @main() {\n')[1].split('\n}')[0]
def select(text):
    targets=[];count=0
    for section in re.split(r'(?=^; <label>:)',body(text),flags=re.M):
        lines=[s.strip() for s in section.splitlines() if s.startswith('  ')]
        assert lines and all(s.startswith(('br ','ret ','call ','store ','%')) for s in lines)
        if len(lines)>=2 and 'icmp ult i32' in lines[-2] and lines[-2].endswith(', 16384'):
            m=re.fullmatch(r'br i1 %(\d+), label %(\d+), label %(\d+)',lines[-1])
            assert m
            prior=body(text).split('; <label>:'+m[2]+' ',1)[1].split('; <label>:',1)[0]
            if prior.count('call void @dx.op.textureStore.')==2:
                targets.append((count+len(lines)-1,lines[-1]))
        count+=len(lines)
    assert len(targets)==2,targets
    return targets
def emit(h,mode,phase):
    targets=select(dis(h))
    picks=[q[0] for q,m in zip(targets,mode,strict=True) if int(m)]
    out=d/f'{h}-{mode}.dxil'
    if phase=='emit' and not out.exists():
        env=src.environment('off',out)
        del env['STUDY_MASK_MODE']
        env['STUDY_LOOP']=' '.join(map(str,picks))
        with (r/(out.stem+'.log')).open('w') as log:
            sp.run([exe,src.data/(h+'.cdxil'),src.rows[h]['mode']],cwd=tree,env=env,stdout=log,stderr=log,check=True)
        out.with_suffix('.sha').write_text(sha(exe)+' '+sha(out)+'\n')
    assert out.with_suffix('.sha').read_text()==sha(exe)+' '+sha(out)+'\n'
    assert out.with_suffix('.root').read_bytes()==file(h,'.root').read_bytes()
    assert out.with_suffix('.layout').read_bytes()==(src.direct/(h+'.layout')).read_bytes()
    assert (sha(out)==sha(file(h,'.dxil')))==(not picks)
    return out
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:
        for h in family:
            if len(sys.argv)>2 and not h.startswith(sys.argv[2]):continue
            for mode in ['00','10','01','11']:
                p=emit(h,mode,sys.argv[1])
                print(p.name,p.stat().st_size,select(dis(h)),flush=True)
