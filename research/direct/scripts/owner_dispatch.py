"""Exercise both routes with independently validated buffers on the original encoder."""
from owners_test import *
from ssa import root
dest=r/'owner-guard'
def series():
    known=sorted(inputs())
    unknown=[(h,17,28,3 if h==1 else 20,0) for h in range(3)]
    assert not set(unknown)&set(known)
    for slot,split in [(39,True),(0,True),(4096,True),(39,False)]:
        group=f'{slot}-{int(split)}'
        tests=[]
        if slot==39 and split:tests+=[(shape,0,1) for shape in known]
        for mode in [0,1,5]:
            for shape in diag()+unknown:tests.append((shape,mode,3))
        if not split:tests+=[(shape,2,1) for shape in unknown]
        yield group,slot,split,[(shape,mode,reps,int(shape in known and slot==39 and split)) for shape,mode,reps in tests]
def device():
    assert hashes()==json.loads((d/'selector.json').read_text())
    dest.mkdir()
    for group,slot,split,tests in series():
        p=dest/group;p.mkdir()
        lines=[]
        for shape,mode,reps,_ in tests:
            for v,name in enumerate(variants):lines.append(' '.join(map(str,[v,name,*shape,mode,-1,reps]))+'\n')
        (p/'plan.txt').write_text(''.join(lines))
        env=dict(os.environ,SLOT=str(slot))
        for k in ['SPLIT','MSL_ONLY']:env.pop(k,None)
        if split:env['SPLIT']='1'
        with (p/'plan.txt').open() as f,(p/'measure.csv').open('w') as out,(p/'load.log').open('w') as log:
            sp.run([binary,p/'outputs.bin'],cwd=work,stdin=f,stdout=out,stderr=log,env=env,check=True)
    sp.run([root/'agx/scripts/extract',*[work/f'h{h}-owner.metallib.archive' for h in range(3)]],check=True,stdout=sp.DEVNULL)
    (dest/'hashes.json').write_text(json.dumps(hashes(),indent=2))
def check():
    assert hashes()==json.loads((dest/'hashes.json').read_text())
    stats=Counter()
    with (r/'owner-dispatch.csv').open('w') as out:
        w=csv.writer(out);w.writerow('h m k n s mode repeats slot split chosen corruptions'.split())
        for group,slot,split,tests in series():
            p=dest/group
            rows=list(csv.DictReader((p/'measure.csv').open()))
            logs=[list(map(int,row.split(',')[1:])) for row in (p/'load.log').read_text().splitlines() if row.startswith('binding,')]
            assert len(logs)==len(tests) and len(rows)==3*len(tests)
            with (p/'outputs.bin').open('rb') as f:
                for i,(shape,mode,reps,selected) in enumerate(tests):
                    h,m,k,n,s=shape
                    fault=11*split+3*selected
                    assert logs[i]==[h,slot,mode,int(split),selected,fault]
                    stats['rejected']+=fault
                    stats['selected' if selected else 'fallback']+=1
                    for j,name in enumerate(variants):
                        row=rows[3*i+j]
                        assert row['kernel']==name and row['vs_capture']==row['guard']=='0'
                        assert [int(row[a]) for a in 'shader m k n slice mode reps'.split()]==[*shape,mode,reps]
                        data=f.read(m*n*2);expected=f.read(m*n*2)
                        assert len(data)==len(expected)==m*n*2
                        if not j:base=data
                        assert data==base
                        if data!=expected:
                            errors=[(x,y) for x,y in zip(memoryview(data).cast('H'),memoryview(expected).cast('H')) if x!=y]
                            assert mode==5 and all((x&32767)>31744 and (y&32767)>31744 for x,y in errors)
                        stats['arrays']+=1
                    w.writerow([*shape,mode,reps,slot,int(split),selected,fault])
                assert not f.read(1)
    for h in range(3):
        a,b=[sha(work/f'h{h}-{tag}.metallib.archive.bin') for tag in ['owner','viewthrpf']]
        print('main',h,a==b,a)
        assert a==b
    print(dict(stats))
if __name__=='__main__':
    for cmd in sys.argv[1:]:
        if cmd=='device':device()
        elif cmd=='check':check()
        elif cmd=='view':
            for label in ['viewDiag','viewRev','viewFull']:audit(label)
            compare('viewLong');compare('viewStress',True)
        else:raise ValueError(cmd)
