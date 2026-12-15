"""Adapt only our hand-authored, direct AIR reference to partial rows.
Support the three measured layouts. Still requires K a positive multiple of 4,
a nonempty segment and no overlap of output writes with inputs.
"""
from emit import library,llvm,Path
root=Path(__file__).resolve().parents[2]
dest=root/'replay/artifacts/shapes'
H='<4 x half>'
def build(h):
    text=(root/'direct/artifacts/gemm.ll').read_text()
    def replace(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    if h:
        for name in ['row','col']:replace(f'shl i32 %{name}group, 6',f'shl i32 %{name}group, 5')
        replace('!"air.max_work_group_size", i32 256','!"air.max_work_group_size", i32 64')
    for i in range(1,4):
        # All invalid loads use the first in-range row of this lane.
        replace(f'  %ar{i} = mul i32 %row{i}, %k',f'''  %live{i} = icmp ult i32 %row{i}, %rows
  %safe{i} = select i1 %live{i}, i32 %row{i}, i32 %row
  %ar{i} = mul i32 %safe{i}, %k''')
        replace(f'  %or{i} = mul i32 %row{i}, %stride',f'''  br i1 %live{i}, label %part{i}, label %exit
part{i}:
  %or{i} = mul i32 %row{i}, %stride''')
    if h==1:
        # N is exactly three. R16 has no padding between rows. No fourth
        # component read even on the last B row. All A rows remain vectorized.
        replace('%stride = lshr i32 %cols, 2','%stride = add i32 0, 3')
        for n in ['b','out']:
            replace(f'%{n}offset = shl i32 %{n}base, 1',f'%{n}offset = shl i32 %{n}base, 3\n  %{n}scalar = bitcast {H} addrspace(1)* %{n} to half addrspace(1)*')
        for buf,prefix in [('b','b'),('out','o')]:
            for i in range(4):
                name=prefix+str(i)
                lines=[];stores=[]
                last='zeroinitializer'
                for j in range(3):
                    op=f'%{name}l{j}'
                    to='%'+name if j==2 else op+'vec'
                    lines.append(f'''  {op}idx = add i32 %{prefix}i{i}, {j}
  {op}ptr = getelementptr half, half addrspace(1)* %{buf}scalar, i32 {op}idx
  {op}x = load half, half addrspace(1)* {op}ptr, align 2
  {to} = insertelement {H} {last}, half {op}x, i32 {j}''')
                    last=to
                    stores.append(f'''  {op}val = extractelement {H} %res{i}, i32 {j}
  store half {op}val, half addrspace(1)* {op}ptr, align 2''')
                replace(f'''  %{name}ptr = getelementptr {H}, {H} addrspace(1)* %{buf}, i32 %{prefix}i{i}
  %{name} = load {H}, {H} addrspace(1)* %{name}ptr, align 8''','\n'.join(lines))
                if buf=='out':replace(f'  store {H} %res{i}, {H} addrspace(1)* %o{i}ptr, align 8','\n'.join(stores))
    return text

def save(h,label,text):
    module=llvm.parse_assembly(text)
    module.verify()
    stem=dest/f'h{h}-{label}'
    stem.with_suffix('.ll').write_text(text)
    lib=library(module.as_bitcode(),b'gemm')
    stem.with_suffix('.metallib').write_bytes(lib)
    print(stem.name,len(lib))
if __name__=='__main__':
    for h in range(3):save(h,'direct',build(h))
