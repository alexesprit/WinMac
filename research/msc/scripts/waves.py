"""DXC → same D3DMetal converter. Compare exposed and explicit participation."""
from pathlib import Path
import subprocess as sp,os,sys,hashlib
root=Path(__file__).resolve().parents[2]
a=root/'msc/artifacts'
d=a/'waves'
d.mkdir(exist_ok=True)
dx=d/'dxc'
dll=Path.home()/'WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libdxcompiler.dylib'
template='''[RootSignature("RootFlags(CBV_SRV_UAV_HEAP_DIRECTLY_INDEXED)")]
[numthreads(64,1,1)]
void main(uint3 id:SV_DispatchThreadID) {
    ByteAddressBuffer src=ResourceDescriptorHeap[0];
    RWByteAddressBuffer dst=ResourceDescriptorHeap[1];
    uint u=uint(asfloat(src.Load(12*id.x)));
    bool live=(u&1u)!=0;
    uint r=0xabad1deau;
    BODY
    dst.Store(32*id.x,r);
}
'''
expr={
    'active':'WaveActiveBallot(true).x','vote':'WaveActiveBallot((u&8u)!=0).x',
    'first':'WaveReadLaneFirst(u)','leader':'uint(WaveIsFirstLane())','sum':'WaveActiveSum(u)',
    'prefix':'WavePrefixSum(u)'
}
explicit={
    'active':'WaveActiveBallot(live).x',
    'vote':'WaveActiveBallot(live && (u&8u)!=0).x',
    'first':'WaveReadLaneAt(u,firstbitlow(WaveActiveBallot(live).x|0x80000000u))',
    'leader':'uint(WaveGetLaneIndex()==firstbitlow(WaveActiveBallot(live).x|0x80000000u))',
    'sum':'WaveActiveSum(live ? u:0u)','prefix':'WavePrefixSum(live ? u:0u)'
}
def bodies():
    yield 'eager_vote','uint q=WaveActiveBallot((u&9u)==9u).x; if(live)r=q;'
    for op in expr:
        yield 'branch_'+op, 'if(live)r='+expr[op]+';'
        yield 'guard_'+op, 'uint q='+explicit[op]+'; if(live)r=q;'
def make():
    sp.run(['sh','tools/macos/dxc-d3dmetal.sh',dx],cwd=root.parent,check=True)
    for n,code in bodies():
        f=d/(n+'.hlsl');f.write_text(template.replace('BODY',code))
        sp.run([dx,'-T','cs_6_6','-E','main','-Fo',d/(n+'.dxil'),f,'-O3'],env=dict(os.environ,DXC_LIB=str(dll)),check=True)
def convert():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[n for n,_ in bodies()]],check=True)
if __name__=='__main__':(make if sys.argv[1]=='make' else convert)()
