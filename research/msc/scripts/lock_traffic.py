"""For two full host SIMD groups, try a single writer and partner-only reload.
Private fixture diagnostic only. Leave the barriers in place."""
from lock_bench import *
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
gep=re.compile(r'  (%[\w.]+) = getelementptr \[2 x i32\], \[2 x i32\] addrspace\(3\)\* (@(?:lockstep|vote\d+)), i64 0, i64 (%[\w.]+)')
store=re.compile(r'  store i32 (%[\w.]+), i32 addrspace\(3\)\* (%[\w.]+), align 4')
bar='  call void @air.wg.barrier(i32 2, i32 1)'
def change(ll,leader,peer):
    assert '!"air.max_work_group_size", i32 64}' in ll
    assert '!{i32 0, !"air.thread_index_in_simdgroup"' in ll
    assert len(re.findall(r'^define ',ll,re.M))==1
    lines=ll.splitlines();new=lines[:]
    redirects={};k=peers=0
    for i,line in enumerate(lines):
        if line.startswith('define '):block=str(len(re.findall(r'%[0-9]+\b',line)))
        if m:=re.match(r'^([-\w.]+):',line):block=m[1]
        m=gep.fullmatch(line)
        if not m:continue
        p,slot,wave=m.groups()
        val,ptr=store.fullmatch(lines[i+1]).groups()
        assert p==ptr and lines[i+2]==bar and slot in lines[i+3]
        a=f'%pub.{k}'
        if leader:
            new[i+1]=f'''  {a}.lane = icmp eq i32 %0, 0
  br i1 {a}.lane, label {a}.yes, label {a}.join
{a[1:]}.yes:
{lines[i+1]}
  br label {a}.join
{a[1:]}.join:'''
            redirects[block]=a+'.join'
        if peer and slot in lines[i+4]:
            x,y=[lines[i+j].split()[0] for j in [3,4]]
            assert lines[i+5].endswith(f' = or i32 {x}, {y}')
            assert all('load i32,' in lines[i+j] and f'i64 0, i64 {j-3})' in lines[i+j] for j in (3,4))
            new[i+3]=f'''  {a}.other = xor i64 {wave}, 1
  {a}.ptr = getelementptr [2 x i32], [2 x i32] addrspace(3)* {slot}, i64 0, i64 {a}.other
  {x} = load i32, i32 addrspace(3)* {a}.ptr, align 4'''
            new[i+4]=f'  {y} = or i32 {val}, 0'
            peers+=1
        k+=1
    assert k>0 and (not peer or peers>0)
    if leader:
        for i,s in enumerate(new):
            if ' = phi ' in s:
                new[i]=re.sub(r'(?<=, )%([-\w.]+)(?= \])',lambda m:redirects.get(m[1],m[0]),s)
    result='\n'.join(new)+'\n'
    assert result.count(bar)==ll.count(bar)
    return result,k,peers
def make(infile,out):
    ll=Path(str(infile)+'-typed.original.ll').read_text()
    for mode,a,b in [('writer',1,0),('peer',0,1),('both',1,1)]:
        text,k,p=change(ll,a,b)
        dest=f'{out}_{mode}'
        Path(dest+'.input.ll').write_text(text)
        write(str(infile),dest,'verify',text)
        print(mode,k,p,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':
        for program in names:
            make(d/f'large_{program}_v2',d/f'large_{program}')
        r=root/'replay/artifacts'
        make(r/'hair-v2',r/'hair')
        src=r/'A-hair'
        dst=str(src)+'-writer'
        text,k,p=change(Path(str(src)+'-typed.original.ll').read_text(),True,False)
        assert (k,p)==(145,0)
        Path(dst+'.input.ll').write_text(text)
        write(str(src),dst,'verify',text)
    else:execute('lock-traffic',names,['v2','writer','peer','both'])
