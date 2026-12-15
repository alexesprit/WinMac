"""Real GFX10 buffer selection, optional predication and both load orders."""
from inner import *
labels=['keys','partial','reverse']
def build(cap=0):
    p=tree/relative/'waterfall_tests.rs'
    s=p.read_text().split('// DYNAMIC KEYS')[0]
    if 'ResourceType::Srv, 264,' not in s:
        s=s.replace('            views,','            views,\n            range(ResourceType::Srv, 264, 4, 0, 0),')
    p.write_text(s+'// DYNAMIC KEYS\n'+(root/'msc/src/inner_dynamic.rs').read_text())
    for k in ('base','inner'):
        env=dict(os.environ,INNER_OUT=str(fixtures),VARIANT=k+(str(cap) if cap else ''))
        if k=='inner':env.update(STUDY_INNER='1',STUDY_REORDER='1')
        if cap:env.update(WINMAC_SHADER_LOOP_LIMIT=str(cap))
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--features','diagnostics','--lib','dynamic_images','--','--nocapture'],cwd=tree,env=env,check=True)
    for c in labels:
        for ext in ['gfx','dxil']:
            v=[(fixtures/f'tex_{c}_{k}{cap or ""}.{ext}').read_bytes() for k in ['base','inner']]
            assert (v[0]==v[1])==(ext=='gfx'),(c,ext)
def convert(cap=''):
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[f'tex_{c}_{v}{cap}' for c in labels for v in ['base','inner']]],check=True)
if __name__=='__main__':
    for op in sys.argv[1:]:dict(build=build,convert=convert,cap=lambda:build(40),cconvert=lambda:convert(40))[op]()
