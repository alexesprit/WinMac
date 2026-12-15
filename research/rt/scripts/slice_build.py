"""Isolate one retained arithmetic loop. No private instructions embedded here."""
from slice_memory import *
from mask_edit import rewrite,write
from check_cfg import compare
import mask_run
def rename(text):
    return re.sub(r'^(\d+):',r'slice\1:',re.sub(r'%(\d+)\b',r'%slice\1',text),flags=re.M)
def wrapper(text):
    fixture=(mask_run.d/'profile_pass1-typed.original.ll').read_text()
    main=fixture[:fixture.index('  br label %30')].replace('%res_heap.1.unpack','%res_heap.80.unpack')
    assert fixture.splitlines()[1:3]==text.splitlines()[1:3]
    for slot,offset in [(81,72),(25,96)]:
        main+=f'''  %loc{slot} = getelementptr inbounds i8, i8 addrspace(2)* %8, i64 {offset}
  %ab{slot} = bitcast i8 addrspace(2)* %loc{slot} to i8 addrspace(1)* addrspace(2)*
  %res_heap.{slot}.unpack = load i8 addrspace(1)*, i8 addrspace(1)* addrspace(2)* %ab{slot}, align 8
'''
    # Direct program inputs replace upstream data flow. Outer loop feeds and returns
    # bit-preserving accumulators and always handles exactly eight masks per lane.
    main+='''  %slice50427 = fadd float %17, 2.500000e-01
  %slice50430 = fsub float 5.000000e-01, %17
  %slice50524 = fadd float %17, 7.500000e-01
  %slice53085 = fadd float %17, 1.000000e+00
  %baseid = shl i32 %14, 3
  br label %begin

begin:
  br label %outer

outer:
  %slice53215 = phi i32 [ 0, %begin ], [ %slice55543, %slice55539 ]
  %slice53216 = phi i32 [ 0, %begin ], [ %slice55540, %slice55539 ]
  %slice53217 = phi i32 [ 0, %begin ], [ %slice55541, %slice55539 ]
  %slice53218 = phi i32 [ 0, %begin ], [ %slice55542, %slice55539 ]
  %index = add i32 %baseid, %slice53215
  %address = getelementptr i32, i32 addrspace(1)* %res_heap..unpack17, i32 %index
  %loaded = load i32, i32 addrspace(1)* %address, align 4
  %first = icmp eq i32 %slice53215, 0
  %valid = select i1 %first, i32 -256, i32 -1
  br label %slice53239

slice53239:
  %slice53240 = and i32 %loaded, %valid
'''
    start=text.index('  %53241 =')
    end=text.index('  %55545 =',start)
    main+=rename(text[start:end])
    main+='''  br i1 %slice55544, label %output, label %outer

output:
  %outbase = shl i32 %14, 2
'''
    for i,value in enumerate(['%slice55540','%slice55541','%slice55542','%14']):
        main+=f'''  %ix{i} = add i32 %outbase, {i}
  %dst{i} = getelementptr i32, i32 addrspace(1)* %res_heap.2.unpack6, i32 %ix{i}
  store i32 {value}, i32 addrspace(1)* %dst{i}, align 4
'''
    main+='''  br label %common.ret

common.ret:
  ret void'''
    suffix=fixture[fixture.index('\n}\n'):]
    calls=set(re.findall(r'@air\.[\w.]+',main))-set(re.findall(r'@air\.[\w.]+',suffix))
    assert len(calls)==7 and 'attributes #2 = { nounwind readnone }' in text and 'attributes #0 = { nounwind readnone }' in fixture
    for name in sorted(calls):
        line,=[s for s in text.splitlines() if s.startswith('declare ') and name+'(' in s]
        assert line.endswith(' #2')
        suffix=suffix.replace('\nattributes #0','\n'+line[:-1]+'0\n\nattributes #0')
    return main+suffix
def certify(original,current):
    # Verify every printed loop instruction, edge and operand. Ignore printer comments.
    def normalized(s):
        return [line.split(';',1)[0].rstrip() for line in s.splitlines() if line.strip()]
    ref=normalized(rename(original[original.index('  %53241 ='):original.index('  %55545 =')]))
    copy=normalized(current[current.index('  %slice53241 ='):current.index('  br i1 %slice55544,')])
    assert ref==copy,next(((a,b) for a,b in zip(ref,copy) if a!=b),(len(ref),len(copy)))
    print('preserved',len(ref),'lines including labels')
    print('wrapper',compare(current,True,'union'))
def extra(s,mode):
    if mode in ['both','skip','wrong']:
        find='br i1 %slice53257, label'
        assert s.count(find)==1
        s=s.replace(find,'br i1 true, label')
    if mode in ['clear','both']:
        key='  %slice55534 = icmp eq i32 %slice53250, %slice53255'
        other='%slice55536 = xor i32 %slice53255, %slice53250'
        assert s.count(key)==s.count(other)==1
        s=s.replace(key,'''  %subone = add i32 %slice53250, -1
  %bitsleft = and i32 %subone, %slice53250
  %slice55534 = icmp eq i32 %bitsleft, 0''').replace(other,'%slice55536 = or i32 %bitsleft, 0')
    return s
def build():
    text=check()
    assert sha(file(target,'-typed.original.ll'))=='89898b9b0c32251d1d483082461a65fad10d59dd1380aecbf7c9c64e092864f8'
    src=str(mask_run.d/'profile_pass1')
    write(src,str(slice_dir/'union'),'verify',wrapper(text))
    before=(slice_dir/'union.ll').read_text()
    certify(text,before)
    for mode in ['broadcast','lane','skip','clear','both','wrong']:
        alt,w=rewrite(before,'broadcast' if mode=='broadcast' else 'lane')
        assert len(w)==1
        if mode=='wrong':alt=before
        write(src,str(slice_dir/mode),'verify',extra(alt,mode))
if __name__=='__main__':build()
