"""Reuse the WinMac Wave32 test builder and run it through the proof."""
from water_series import *
def prepare():
    folder=tree/relative
    mod=folder/'mod.rs'
    if 'mod dimension_tests;' not in mod.read_text():
        edit(mod,'mod waterfall_tests;','mod waterfall_tests;\n#[cfg(test)]\nmod dimension_tests;')
    s=(folder/'waterfall_tests.rs').read_text()
    s=s[:s.index('use windows::')]+'use super::{HostShader,lower};\n'+s[s.index('use crate::native'):]
    s=s[:s.index('    if let Ok(mut v) = validator::')]+'    shader\n}\n'+(rt/'water_controls.rs').read_text()
    s=s.replace('host_wave32: false','host_wave32: true').replace('narrow_waves: false','narrow_waves: true').replace('rsrc2: 2 << 1,','rsrc2: 2 << 1 | 1 << 7,')
    s=s.replace('ResourceType::Uav, 16','ResourceType::Uav, 256')
    s=s.replace('    assert_eq!(lowered.nonuniform_handles, nonuniform_handles);\n    assert!(!lowered.wave_ops);','''    eprintln!("handles {} waves {} {:?}",lowered.nonuniform_handles,lowered.wave_ops,res.waterfall);
    assert_eq!(lowered.nonuniform_handles,nonuniform_handles);''')
    (folder/'dimension_tests.rs').write_text(s)
def test(mode,what,live=False):
    env=dict(os.environ,DIM_FOLDER=str(b),STUDY_DIM_MODE=mode)
    env.pop('STUDY_MASK_MODE',None)
    if live:env['STUDY_SSA']='1'
    else:env.pop('STUDY_SSA',None)
    cmd=['cargo','test','--offline','-q','-p','winmac-shader','--features','diagnostics','--lib',what,'--','--nocapture']
    log=l/(('live-' if live else '')+f'{mode}-{what}.log')
    with log.open('w') as fd:sp.run(cmd,cwd=tree,env=env,stdout=fd,stderr=fd,check=True)
    print(mode,what,flush=True)
counts=(1,2,4,8,16,32)
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='prepare':prepare()
        if op=='test':test('width','dimension_mutations')
        if op=='all':test('width','resource::tests')
        if op=='live':
            for mode in ['stock','width']:test(mode,'dimension_kernels',True)
        if op=='kernels':
            for mode in ['stock','width']:test(mode,'dimension_kernels')
            for n in counts:
                assert sha(b/f'd{n}-stock.gfx')==sha(b/f'd{n}-width.gfx')
                assert sha(b/f'd{n}-stock.dxil')!=sha(b/f'd{n}-width.dxil')
        if op=='msc':convert([f'd{n}-{v}' for n in counts for v in ['stock','width']])
