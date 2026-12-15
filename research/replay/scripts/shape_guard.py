"""Select SRV or tagged after constructing the real descriptor heap."""
from shape_bench import *
def build_guard():
    source=(work/'bench-study.m').read_text()
    def edit(a,b):
        nonlocal source
        assert source.count(a)==1
        source=source.replace(a,b)
    edit('static void reference(', (root/'replay/src/shape_guard.h').read_text()+'\nstatic void reference(')
    edit('      Entry entries[4] = {};','''      Entry entries[4] = {};
      NSMutableArray *views=[NSMutableArray array];
      NSMutableArray *buffers=[NSMutableArray array];''')
    edit('        Entry ent = {r.gpuAddress+offset,','''        [views addObject:t];
        [buffers addObject:r];
        Entry ent = {r.gpuAddress+offset,''')
    edit('      [e setBuffer:heap offset:0 atIndex:0];','''      if (v==2) {
        BOOL ok=independent(h,top.root[4],top.srv,heap,dummy,cfg,buffers,views,0);
        check(ok==split,@"unexpected binding result");
        int probes=0;
        if (ok) {
          for (int fault=1;fault<=9;fault++) {
            check(!independent(h,top.root[4],top.srv,heap,dummy,cfg,buffers,views,fault),@"corrupt test record accepted");
            probes++;
          }
          check(!independent(h,top.root[4],top.srv+4,heap,dummy,cfg,buffers,views,0),@"wrong formats pointer");
          check(!independent(h==1?0:1,top.root[4],top.srv,heap,dummy,cfg,buffers,views,0),@"wrong format");
          probes+=2;
        }
        id<MTLComputePipelineState> choice=ps[h][ok?2:1];
        check(choice!=nil,@"missing pipeline");
        [e setComputePipelineState:choice];
        fprintf(stderr,"binding,%d,%u,%d,%d,%d,%d\\n",h,slot,mode,split,ok,probes);
      }
      [e setBuffer:heap offset:0 atIndex:0];''')
    (work/'bench-guard.m').write_text(source)
    sp.run(['xcrun','clang','-O3','-ffp-contract=off','-fobjc-arc','-framework','Metal','-framework','Foundation','bench-guard.m','-o','bench-guard'],cwd=work,check=True)
def validate():
    cases=[]
    for slot in [0,39,4096]:
        for split in [False,True]:
            for h,m,k,n,s in diag():
                for mode in [0,1,5]:
                    cases.append((slot,split,h,m,k,n,s,mode))
            # A and C actually overlap in this additional one-group control.
            if not split:
                for h in range(3):cases.append((slot,split,h,17,28,3 if h==1 else 20,0,2))
    out=raw/'guard'
    out.mkdir()
    binary=work/'bench-guard'
    with (out/'decisions.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('h slot mode split selected rejected'.split())
        for slot in [0,39,4096]:
            for split in [False,True]:
                group=[case for case in cases if case[:2]==(slot,split)]
                d=out/f'{slot}-{int(split)}';d.mkdir()
                lines=[]
                for _,_,h,m,k,n,s,mode in group:
                    for v,name in enumerate(['current','tagged','srv']):
                        lines.append(f'{v} {name} {h} {m} {k} {n} {s} {mode} -1 1')
                env=dict(os.environ,SLOT=str(slot))
                env.pop('SPLIT',None);env.pop('MSL_ONLY',None)
                if split:env['SPLIT']='1'
                (d/'plan.txt').write_text('\n'.join(lines)+'\n')
                with (d/'plan.txt').open() as inp,(d/'measure.csv').open('w') as results,(d/'log').open('w') as log:
                    sp.run([binary,d/'outputs.bin'],cwd=work,env=env,stdin=inp,stdout=results,stderr=log,check=True)
                decisions=[list(map(int,s.split(',')[1:])) for s in (d/'log').read_text().splitlines() if s.startswith('binding,')]
                assert len(decisions)==len(group)
                for row in decisions:w.writerow(row)
    (out/'hashes.json').write_text(json.dumps({p.name:sha(p) for p in [binary,work/'bench-guard.m',*[work/f'h{h}-{k}.metallib' for h in range(3) for k in ['current','tagged','srv']]]},indent=2))
def check_guard():
    out=raw/'guard'
    trials=0
    for d in out.glob('*-*'):
        if not d.is_dir():continue
        records=list(csv.DictReader((d/'measure.csv').open()))
        with (d/'outputs.bin').open('rb') as f:
            for r in records:
                assert r['guard']==r['vs_capture']=='0'
                size=2*int(r['m'])*int(r['n'])
                got=f.read(size);expected=f.read(size)
                assert len(got)==len(expected)==size
                if r['kernel']=='current':reference=got
                assert got==reference
                if int(r['mode'])!=5:assert got==expected
                trials+=1
            assert not f.read(1)
    stats=list(csv.DictReader((out/'decisions.csv').open()))
    assert trials==3*len(stats)==189
    yes=sum(int(v['selected']) for v in stats)
    neg=sum(int(v['rejected']) for v in stats)
    assert yes==27 and neg==11*yes
    print(trials,'outputs',yes,'selected',len(stats)-yes,'fell back',neg,'corrupt records refused')
if __name__=='__main__':
    if 'build' in sys.argv:build_guard()
    if 'run' in sys.argv:validate()
    if 'check' in sys.argv:check_guard()
