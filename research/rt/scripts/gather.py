"""Isolate a loaded 3D-sampling block. All material derived from the retained
shader, including generated host IR, is written only to the local artifact area.
"""
from traversal import Graph,names,file,r,root,sha,hot
from pathlib import Path
import os,sys,re,subprocess as sp,csv,collections
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
folder=root/'rt/artifacts/gather'
folder.mkdir(exist_ok=True)
key='776d835da5ffa646'
fields='%.unpack455 %.unpack504 %.unpack536 %.unpack538 %.unpack540 %.unpack576 %1366 %1507 %1591 %1616 %1630 %631 %659 %1720 %1721 %1722'.split()
results='%.unpack638 %.unpack644 %2007 %2013 %2019 %2025 %2030 %2035 %2040 %2071 %2077 %2083 %2091'.split()
flags='%1795 %1876 %2092'.split()
tex=[f'%res_heap.{17+i}.unpack{220+i*5}' for i in range(5)]
params=['%res_heap.8.unpack','%res_heap.13.unpack']
sampler='%.55.unpack'
copies={'%1111':fields[1],'%1367':'%1366','%1508':'%1507','%1592':'%1591','%1214':fields[3]}
T='%struct._texture_3d_t addrspace(1)*'
S='%struct._sampler_t addrspace(2)*'
def rename(s):return re.sub(r'%(\d+)\b',r'%g\1',s)
def original():
    f=file(key,'-typed.original.ll')
    assert sha(f)=='cc7cb3df97c95210fcc9b193f8ff0b62991df365b88cb40e0a6f5c4dcd276ee6'
    text=f.read_text()
    g=Graph(text,True)
    seq=g.lines['%1719']
    assert len(seq)==404 and all(g.s[x].startswith('phi ') for x in seq[:3])
    assert g.s[seq[-1]].startswith('br i1 %2092,')
    body=seq[3:-1];live=set(body)
    assert all(g.s[t]=='bitcast float '+f+' to i32' for t,f in copies.items())
    assert g.s['%1232']=='icmp eq i32 %1231, 0' and g.s['%1231']=='and i32 %1214, 2139095040'
    outside={v for x in body for v in names.findall(g.s[x]) if v not in live and v in g.s}
    supplied=set(fields+tex+params+[sampler,'%1232']+list(copies)[:-1])
    assert supplied==outside,(supplied^outside)
    outputs={x for x in body if g.users[x]-live}
    assert outputs==set(results+['%2092','%1962','%2041','%2078','%2084']),outputs
    for x,y in zip(['%1962','%2041','%2078','%2084'],[results[i] for i in [0,8,10,11]]):
        assert g.s[x]=='bitcast float '+y+' to i32'
    code=''.join('  '+x+' = '+g.s[x]+'\n' for x in body)
    assert code in text
    assert code.count('load float')==14
    for x in body:
        v=g.s[x]
        if 'getelementptr' in v:
            m=re.fullmatch(r'getelementptr i8, i8 addrspace\(1\)\* (%[\w.]+), i64 (\d+)',v)
            assert m[1] in params and int(m[2])%4==0 and int(m[2])<4096
    used=set(re.findall(r'@air\.([\w.]+)',code))
    assert used=={'fma.f32','fast_saturate.f32','fast_fmax.f32','fast_sqrt.f32','sample_texture_3d.v4f32'}
    return text,rename(code)
def feed():
    data=''
    for j,x in enumerate(fields):
        name=x if j!=15 else '%last'
        data+=f'''  %ix{j} = add i32 %base, {j}
  %src{j} = getelementptr float, float addrspace(1)* %inputs, i32 %ix{j}
  {name} = load float, float addrspace(1)* %src{j}, align 4
'''
    for name,src in {**copies,'%1722':'%last'}.items():
        data+=f'  {name} = bitcast float {src} to i32\n'
    data+='''  %1231 = and i32 %1214, 2139095040
  %1232 = icmp eq i32 %1231, 0
'''
    return rename(data)
def store():
    ir=''
    for j,k in enumerate(results+flags):
        expr=f'bitcast float {k} to i32' if j<len(results) else f'zext i1 {k} to i32'
        ir+=f'''  %word{j} = {expr}
  %ox{j} = add i32 %base, {j}
  %dst{j} = getelementptr i32, i32 addrspace(1)* %outputs, i32 %ox{j}
  store i32 %word{j}, i32 addrspace(1)* %dst{j}, align 4
'''
    return rename(ir)+'  ret void\n'
def gpu():
    text,body=original()
    header=text[:text.index('@air_code =')]+text[text.index('define void @main'):text.index('  %9 = bitcast')]
    start='''  %localx = extractelement <3 x i32> %0, i32 0
  %localy = extractelement <3 x i32> %0, i32 1
  %group = extractelement <3 x i32> %1, i32 0
  %row = shl i32 %localy, 3
  %gbase = shl i32 %group, 5
  %lane = or i32 %row, %localx
  %idx = add i32 %gbase, %lane
  %base = shl i32 %idx, 4
  %heap = bitcast %struct.res_desc_heap_ab addrspace(2)* %6 to i8 addrspace(2)*
'''
    table=[('%inputs','float addrspace(1)*'),('%outputs','i32 addrspace(1)*')]
    table.extend((x,'i8 addrspace(1)*') for x in params)
    table.extend((x,T) for x in tex)
    for i,(name,kind) in enumerate(table):
        start+=f'''  %o{i} = getelementptr inbounds i8, i8 addrspace(2)* %heap, i64 {24*i+8*(kind==T)}
  %p{i} = bitcast i8 addrspace(2)* %o{i} to {kind} addrspace(2)*
  {name} = load {kind}, {kind} addrspace(2)* %p{i}, align 8
'''
    start+=f'''  %sp = bitcast %struct.smp_desc_heap_ab addrspace(2)* %7 to {S} addrspace(2)*
  {sampler} = load {S}, {S} addrspace(2)* %sp, align 8
'''
    tail=text[text.index('\n}\n')+1:]
    return header+start+feed()+body+store()+tail
def host():
    text,body=original()
    arg=', '.join('i8* '+p for p in params)
    ir=f'''define void @one(i32 %base, float* %inputs, i32* %outputs, {arg}) {{
entry:
'''+feed()
    # Replace the sample by an independently implemented nearest, normalized,
    # clamped 3D lookup on the host, passing three extracted scalars as arguments.
    count=0
    for line in body.splitlines():
        if 'sample_texture_3d' in line:
            xyz=re.search(r'<3 x float> (%\w+), i1 true, <3 x i32> zeroinitializer, i1 true, float 0.000000e\+00, float 0.000000e\+00, i32 0\)$',line)[1]
            assert tex[count] in line and sampler in line
            y=line.split(' = ')[0]
            for axis in range(3):ir+=f'  %coord{count}_{axis} = extractelement <3 x float> {xyz}, i32 {axis}\n'
            args=', '.join(f'float %coord{count}_{axis}' for axis in range(3))
            ir+=f'''  %tex{count} = call <4 x float> @lookup(i32 {count}, {args})
{y} = insertvalue {{ <4 x float>, i8 }} undef, <4 x float> %tex{count}, 0
'''
            count+=1
        else:ir+=line+'\n'
    assert count==5
    ir+=store()+'}\ndeclare <4 x float> @lookup(i32, float, float, float)\n'
    for op,k in [('fast_sqrt','sqrt'),('fma','fma'),('fast_saturate','sat'),('fast_fmax','max')]:
        key='@air.'+op+'.f32('
        declare,=[s for s in text.splitlines() if s.startswith('declare ') and key in s]
        ir+=declare.split(' local_unnamed_addr')[0]+'\n'
        ir=ir.replace(key,'@host_'+k+'(')
    assert '@air.' not in ir
    return ir.replace(' addrspace(1)','').replace(' reassoc nsz arcp contract afn','')
def compile_ir(name,s,passes='verify'):
    dst=folder/name
    dst.with_suffix('.input.ll').write_text(s)
    write(str(file(key,'.metallib').with_suffix('')),str(dst),passes,s)
    return dst.with_suffix('.ll').read_text()
def build():
    _,body=original()
    cpu=host()
    (folder/'host.ll').write_text(cpu)
    built=compile_ir('original',gpu())
    assert body in built
    print('exact instructions',len(body.splitlines()),'live outs',len(results)+1)
if __name__=='__main__':build()
