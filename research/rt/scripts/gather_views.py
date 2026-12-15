"""Qualify separately the sampled result type and address translation under
a pinned 32-cubed, clamp-to-edge, nearest, normalized RGBA16Float contract.
"""
from gather_run import *
def types():
    sp.run(['metal','-mmacosx-version-min=15.0','-fmodules-cache-path='+str(folder/'modules'),
            '-fmetal-math-mode=safe','-c',root/'rt/src/gather_types.metal','-o',folder/'types.air'],check=True)
    sp.run(['metal-opt','-S',folder/'types.air','-o',folder/'types.ll'],check=True)
def edit(mode):
    s=gpu()
    signatures=(folder/'types.ll').read_text().splitlines()
    half=mode=='half'
    require=(['sample_texture_3d.v4f16','convert.f.v4f32.f.v4f16'] if half else
             ['read_texture_3d.v4f32','fast_clamp.v3f32','convert.u.v3i32.f.v3f32'])
    for name in require:
        line,=[line for line in signatures if line.startswith('declare ') and '@air.'+name+'(' in line]
        num={'1':'1','2':'4','3':'2'}[line[-1]]
        if line[:-1].replace(' nocapture readonly','')+num in s.splitlines():continue
        s=s.replace('\nattributes #0 =','\n'+line[:-1].replace(' nocapture readonly','')+num+'\n\nattributes #0 =')
    lines=s.splitlines()
    count=0
    for j,line in enumerate(lines):
        if ' = call { <4 x float>, i8 } @air.sample_texture_3d.v4f32(' not in line:continue
        prefix='%t'+str(count)
        key=line.split(' = ')[0].strip()
        assert tex[count] in line and sampler in line
        assert lines[j+1].endswith(' = extractvalue { <4 x float>, i8 } '+key+', 0')
        if half:
            lines[j]=line.replace('4 x float','4 x half').replace('v4f32','v4f16')
            result=lines[j+1].split(' = ')[0].strip()
            lines[j+1]=f'''  {prefix}h = extractvalue {{ <4 x half>, i8 }} {key}, 0
  {result} = call <4 x float> @air.convert.f.v4f32.f.v4f16(<4 x half> {prefix}h)'''
        else:
            assert mode=='point'
            xyz=re.search(r'<3 x float> (%\w+), i1 true, <3 x i32> zeroinitializer, i1 true, float 0.000000e\+00, float 0.000000e\+00, i32 0\)$',line)[1]
            args=f'{T} {tex[count]}, <3 x i32> %address, i32 0, i32 1'
            if count==0:
                lines[j]=f'''  %scaled = fmul <3 x float> {xyz}, <float 3.200000e+01, float 3.200000e+01, float 3.200000e+01>
  %clamp = call <3 x float> @air.fast_clamp.v3f32(<3 x float> %scaled, <3 x float> zeroinitializer, <3 x float> <float 3.100000e+01, float 3.100000e+01, float 3.100000e+01>)
  %address = call <3 x i32> @air.convert.u.v3i32.f.v3f32(<3 x float> %clamp)
'''
            else:lines[j]=''
            # Verify all three source coordinates independent of SSA names.
            assert re.fullmatch(r'  %g\d+ = insertelement <3 x float> undef, float %g659, i64 0',lines[j-3])
            assert ', float %g631, i64 1' in lines[j-2] and ', float %g1730, i64 2' in lines[j-1]
            assert lines[j-1].startswith('  '+xyz+' =')
            lines[j]+=f'  {key} = call {{ <4 x float>, i8 }} @air.read_texture_3d.v4f32({args})'
        count+=1
    assert count==5
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='types':types()
        elif arg=='build':
            for mode in ['half','point']:compile_ir(mode,edit(mode))
        elif arg in ['gviews','gviews-rev']:
            rev=arg.endswith('rev')
            paths=['original','half','point']
            run(arg,'6543210' if rev else '0123456',paths[::-1] if rev else paths)
        else:raise ValueError(arg)
