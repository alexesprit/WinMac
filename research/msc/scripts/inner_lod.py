"""Use GFX10 explicit LOD and x4 input/output to mimic the proven Resolve sites."""
from inner import *
from inner_dynamic_run import harness
import statistics
programs=['levels','maskedlevels']
variants=['base','inner','branch']
def build():
    f=tree/relative/'waterfall_tests.rs'
    original=f.read_text().split('// EXPLICIT MIPS')[0]
    assert 'study_images' in (tree/relative/'lower.rs').read_text()
    s=(root/'msc/src/inner_dynamic.rs').read_text().replace('fn dynamic_images','fn explicit_mips')
    s=s.replace('[("keys",false,false),("partial",true,false),("reverse",true,true)]','[("levels",false,false),("maskedlevels",true,true)]')
    s=s.replace('w.extend([0xf408_0b02,0xfa00_0420,0xe030_1000,0x800b_1310]); // s[44:47] at 33. v19=keys[id]','''w.push(0x3420_2082); // v16=id*16
        w.extend([0xf408_0b02,0xfa00_0420,0xe038_1000,0x800b_0110,0x7e26_0301]); // t33 -> v1..4, move v1 to v19''')
    s=s.replace('0x7e18_0280,0xbe97_037e','0x7e18_0280,0x7e1a_0280,0x7e1c_0280,0x7e1e_0280,0xbe97_037e')
    s=s.replace('base[21],base[22]', '0xf090_0f08,base[22]') # image_sample_l (0x24)
    s=s.replace('w.extend_from_slice(&base[26..]);','w.extend([base[26],0xe078_1000,base[28],base[29]]);')
    f.write_text(original+'// EXPLICIT MIPS\n'+s)
    for variant in variants:
        env=dict(os.environ,INNER_OUT=str(fixtures),VARIANT=variant,TRACE_INNER='1')
        if variant!='base':env.update(STUDY_INNER='1',STUDY_REORDER='1')
        if variant=='branch':env.update(STUDY_GUARD='1')
        sp.run(['cargo','test','-q','--offline','--lib','-p','winmac-shader','--features','diagnostics','explicit_mips','--','--nocapture'],env=env,cwd=tree,check=True)
    for c in programs:
        for ext in ('gfx','dxil'):
            assert len({(fixtures/f'tex_{c}_{v}.{ext}').read_bytes() for v in variants})==(1 if ext=='gfx' else 3)
def convert():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[f'tex_{c}_{v}' for c in programs for v in variants]],check=True)
if __name__=='__main__':
    for op in sys.argv[1:]:dict(build=build,convert=convert)[op]()
