"""One native main, two physical write layouts. Use the first unused root word."""
from column import *
def toggle(s,route):
    count=0;rows=[]
    if route=='direct':
        ptr='i8 addrspace(2)* %root'
        start='b0:'
        assert set(re.findall(r'%root, i64 (\d+)',s))=={'16','32','40'}
    else:
        ptr='%struct.top_level_global_ab addrspace(2)* %5'
        start=one(s,r'^define void @main\(.*$')
        assert re.findall(r'getelementptr i32, i32 addrspace\(2\)\* %47, i64 (\d+)',s)==['4','5']
    for line in s.splitlines():
        if 'call void @air.write_texture_3d.v4f32' in line:
            point=one(line,r', <3 x i32> (%[\w.]+), <4 x float>')
            tmp=f'%dyn.rot{count}'
            rows.append(f'  {tmp} = shufflevector <3 x i32> {point}, <3 x i32> undef, <3 x i32> <i32 2, i32 1, i32 0>')
            rows.append(f'  {tmp}.pick = select i1 %dyn.choose, <3 x i32> {tmp}, <3 x i32> {point}')
            line=swap(line,{point:tmp+'.pick'});count+=1
        rows.append(line)
        if line==start:rows+=['  %dyn.ptr = bitcast '+ptr+' to i32 addrspace(2)*',
            '  %dyn.flag = load i32, i32 addrspace(2)* %dyn.ptr, align 4',
            '  %dyn.choose = icmp ne i32 %dyn.flag, 0']
    assert count in (4,10)
    return '\n'.join(rows)+'\n'
def host():
    text=(out/'isolated.mm').read_text()
    marker='        [e setBytes:root length:sizeof(root) atIndex:2];'
    assert text.count(marker)==1
    text=text.replace(marker,'''        assert(in.root[0]==0 && in.root[1]==0);
        bool rot=[@(argv[6+i]) hasSuffix:@"-axis.metallib"];
        root[0]=rot;
        fprintf(stderr,"order %u toggle %u\\n",i,rot);
'''+marker)
    (out/'toggle.mm').write_text(text)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-DSTUDY_PRIVATE=1','-I',root/'rt/src','-framework','Foundation','-framework','Metal',out/'toggle.mm','-o',out/'toggle1'],check=True)
def check(tag):
    from column_replay import audit
    rows=audit(tag,'audit')
    times={q[3]:q[7] for q in rows}
    events=(log/tag/'run.log').read_text()
    for i,row in enumerate(rows):
        build=row[3];flag=int(build.endswith('-axis'))
        assert events.count(f'order {i} toggle {flag}\n')==1+row[4]
        if flag:
            other=build[:-5]
            assert sha(out/tag/(build+'.metallib'))==sha(out/tag/(other+'.metallib'))
            assert row[-1]==next(t[-1] for t in rows if t[3]==other)
            print(tag,build,'saving',round(100*(1-times[build]/times[other]),2))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='host':host()
        else:check(arg)
