"""Single first-active operation change. Keep this test local to the matched entry."""
from resolve_observe import *
def first(stage,trace):
    s=code(stage)
    if trace:s=modify(stage,s,'trace')
    old='%1961' if stage=='msc' else '%v1722'
    inp='%1939' if stage=='msc' else '%v1677'
    start='  %1956 = call' if stage=='msc' else '  %v1718 = call'
    i=s.index(start);j=s.index('\n',s.index('  '+old+' = call',i))
    assert s[i:j].count('call i32')==3
    # Keep unnamed LLVM value numbering valid. These constants have no users.
    new=''.join(f'  %{n} = add i32 0, 0\n' for n in (range(1956,1961) if stage=='msc' else [174]))
    new+=f'  {old} = call i32 @air.simd_broadcast_first.u.i32(i32 {inp})'
    s=s[:i]+new+s[j:]
    if trace:
        # Deliberately no stores of ballot or ctz, so the calls can disappear.
        s='\n'.join(l for l in s.splitlines() if not re.match(r'  (?:%ob\.x[01] =|store i32 .*%ob\.x[01],)',l))+'\n'
    assert s.count('call i32 @air.simd_ballot')==code(stage).count('call i32 @air.simd_ballot')-1
    return s
def prepare_first():
    for stage in stages:
        for trace in [True,False]:
            emit(stage,first(stage,trace),ob/(stage+('-seen' if trace else '-first')))
def check_first(tag):
    folder=rr/tag
    info=json.loads((folder/'run.json').read_text())
    image,ref,stats=expected(info['mode'])
    cut=b''.join(b'\xba'*8+ref[j+8:j+16] for j in range(0,len(ref),16))
    assert len(list(csv.DictReader((folder/'device.csv').open())))==len(info['jobs'])*(1+info['reps'])
    summary=[]
    for i,(stage,kind,digest) in enumerate(info['jobs']):
        lib=folder/(stage+'-'+kind+'.metallib')
        assert sha(lib)==digest==sha(ob/lib.name)
        assert (folder/f'gpu-{i}-294.bin').read_bytes()==image
        data=(folder/f'trace-{i}.bin').read_bytes()
        target=cut if kind=='seen' else b'\xba'*len(ref)
        assert len(data)==len(target)
        errs=[sum(a!=b for a,b in zip(memoryview(data).cast('I')[j::4],memoryview(target).cast('I')[j::4])) for j in range(4)]
        native=Path(str(lib)+'.archive.bin')
        original=Path(str(paths[stage])+'.archive.bin').read_bytes()
        print(tag,stage,kind,errs,len(original),native.stat().st_size,original==native.read_bytes(),flush=True)
        summary.append([stage,kind,*errs,len(original),native.stat().st_size,sha(native)])
    with (folder/'results.csv').open('w') as f:
        w=csv.writer(f);w.writerow('stage variant guard0 guard1 source shuffle before after sha'.split());w.writerows(summary)
    return all(not any(z[2:6]) for z in summary)
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare_first()
    if sys.argv[1] in ['run','audit']:
        jobs=[(stage,k,ob/(stage+'-'+k+'.metallib')) for stage in stages for k in ['first','seen']]
        for m in map(int,sys.argv[2:]):
            tag='first-'+str(m)
            if sys.argv[1]=='run':execute(tag,m,jobs)
            check_first(tag)
