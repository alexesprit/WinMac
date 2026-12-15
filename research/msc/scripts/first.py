"""A Wave32 first-lane test that does not leave lane zero live."""
from crosslane import *
from crosslane_run import prepare,execute
ext=tree/'first'
def extend():
    ext.mkdir(exist_ok=True)
    p=tree/'crates/winmac-shader/src/emit/crosslane_tests.rs'
    src=p.read_text().split('// Additional Wave32 cases')[0]
    left=src.index('fn build_wave32_cs')
    right=src.index('thread_local!',left)
    fn=src[left:right]
    fn=fn[:fn.index('    match (pattern, div)')] + '''    // The minimum participating index is mask (one to 31).
    w.push(v_and_b32_imm(4,mask,0));
    if branch {
        w.push(v_cmp_eq_u32_imm(mask,4));
        w.push(s_and_saveexec_b32(12,VCC_LO));
        w.push(s_cbranch_execz(op_words.len() as i16));
        w.extend_from_slice(op_words);
        w.push(s_or_b32(EXEC_LO, EXEC_LO, 12));
    }else{
        w.push(s_mov_b32(12, EXEC_LO));
        w.push(v_cmpx_eq_u32_imm(mask,4));
        w.extend_from_slice(op_words);
        w.push(s_mov_b32(EXEC_LO,12));
    }
''' +fn[fn.index('    w.push(v_lshlrev_b32_imm(5'):]
    fn=fn.replace('build_wave32_cs(pattern: MaskPattern, div: Divergence','build_first(mask:u8,branch:bool')
    fn=fn.replace('host_wave32: false','host_wave32: true').replace('narrow_waves: false','narrow_waves: true')
    fn=fn.replace('mac: Default::default(),','mac: lower::Mac { exec_half_ballot: true, whole_wave: true, exchange: true, ..Default::default() },')
    p.write_text(src+'// Additional Wave32 cases\n'+fn+(root/'msc/src/first.rs').read_text())
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','first_lane_metal','--','--nocapture'],
           cwd=tree,env=dict(os.environ,CROSS_OUT=str(ext)),check=True)
def translate():
    files=sorted(ext.glob('cross_*.dxil'));assert len(files)==20
    for p in files:(d/p.name).write_bytes(p.read_bytes())
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[p.stem for p in files]],check=True)
def dispatch():
    prepare()
    execute(sorted(ext.glob('cross_*.dxil')),'crosslane-first')
if __name__=='__main__':{'build':extend,'convert':translate,'run':dispatch}[sys.argv[1]]()
