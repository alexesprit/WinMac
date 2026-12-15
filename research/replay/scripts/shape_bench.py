"""Reuse the previous 8x8-SIMD-pair and 16x16 descriptor-heap replay.
Inject the same archive lookup as the PR71 adapter. Use only local synthetic inputs.
"""
from shapes import *
def build():
    inputs()
    text=(work/'bench.m').read_text()
    def section(a,b):return text[text.index(a):text.index(b)]
    prefix=text[:text.index('static const char *names')]
    prefix=prefix.replace('ps[3][13]','ps[3][32]')
    helper=section('static void check','static void load')
    archive=(root/'replay/src/archive.h').read_text()
    runner=(root/'replay/src/shape.inc').read_text()
    body=section('static void reference','int main()')
    # Only the original texture heap and the independent AIR's raw ABI.
    body=body[:body.index('    } else {\n      [e setBuffer:a')]+'''    } else {
      check(!overlap && s_valid && p.k%4==0 && ((h==1 && n==3) || (h!=1 && n%4==0)),@"AIR precondition");
      [e setBuffer:split ? source : a offset:split ? 256 : 0 atIndex:0];
      [e setBuffer:b offset:0 atIndex:1];
      [e setBuffer:a offset:0 atIndex:2];
      [e setBytes:&p length:32 atIndex:3];
      tx = ty = h ? 8 : 16;
      gx = (m + 4*tx - 1)/(4*tx);
      gy = (n + 4*ty - 1)/(4*ty);
    }
'''.replace('s_valid','(p.s*256 < p.k)')+body[body.index('    for (int i = 0; i < reps; i++)'):]
    body=body.replace('if (v < 3 || v >= 10) {','if (!direct(v)) {')
    body=body.replace('if ((v == 0 || v == 1) && (mode == 5','if ((mode == 5')
    body=body.replace('@"%d-%d-%d-%d-%d-%d", h, m, k, n, slice, mode','@"%d-%d-%d-%d-%d-%d-%d", h, m, k, n, slice, mode, reps')
    body=body.replace('      free(expected);','''      check(fwrite(A+p.c*8,2,m*n,outputs)==m*n,@"device output");
      check(fwrite(expected+p.c*8,2,m*n,outputs)==m*n,@"host output");
      free(expected);''')
    assert body.count('if (!direct(v))')==1 and body.count('device output')==1
    (work/'bench-study.m').write_text('\n'.join([prefix,helper,archive,runner,body]))
    sp.run(['xcrun','clang','-O3','-ffp-contract=off','-fobjc-arc','-framework','Metal','-framework','Foundation','bench-study.m','-o','bench-study'],cwd=work,check=True)
    if not (work/'matrix.metallib').exists():
        sp.run(['metal','-std=metal4.0','-fno-fast-math','-fmodules-cache-path=modules','-c','matrix.metal','-o','matrix.air'],cwd=work,check=True)
        sp.run(['metal','matrix.air','-o','matrix.metallib'],cwd=work,check=True)
        for h in range(3):shutil.copyfile(work/'matrix.metallib',work/f'h{h}-msl.metallib')
def diag():
    return [(0,200,128,128,0),(1,53,32,3,0),(2,53,32,32,0)]
def run(label,variants,dims,trials=0,reps=32,modes=(0,),split=False,reverse=False,chains=(1,)):
    assert 2<=len(variants)<=32 and 'current'==variants[0]
    plan=[];libs={}
    dest=raw/label;dest.mkdir()
    def schedule(v,q,mode,t,r):
        h,m,k,n,s=q
        name=variants[v]
        f=work/f'h{h}-{name}.metallib';libs[f.name]=sha(f)
        assert (mode!=3 or k==4) and mode not in [4,7] and (mode!=2 or m<=32 and n<=32)
        plan.append([v,name,*q,mode,t,r])
    for q in dims:
        for mode in modes:
            for chain in chains:
                for v in range(len(variants)):schedule(v,q,mode,-1,chain)
        if trials:
            for t in range(-2,trials):
                order=list(range(len(variants)))
                if reverse:order.reverse()
                for j in range(len(variants)):schedule(order[(t+j)%len(variants)],q,0,-2 if t<0 else t,reps)
    (dest/'plan.txt').write_text(''.join(' '.join(map(str,row))+'\n' for row in plan))
    info=dict(variants=variants,libs=libs,reps=reps,trials=trials,split=split,reverse=reverse,chains=chains,
              modes=modes,executable=sha(work/'bench-study'),rows=len(plan),source=sha(work/'bench-study.m'))
    (dest/'manifest.json').write_text(json.dumps(info,indent=2))
    env=dict(os.environ,SLOT='39')
    for k in ['MSL_ONLY','SPLIT']:env.pop(k,None)
    if split:env['SPLIT']='1'
    with (dest/'plan.txt').open() as inp,(dest/'measure.csv').open('w') as f,(dest/'load.log').open('w') as log:
        sp.run([work/'bench-study',dest/'outputs.bin'],cwd=work,env=env,stdin=inp,stdout=f,stderr=log,check=True)
    assert sum(1 for _ in csv.DictReader((dest/'measure.csv').open()))==sum(row[-2]!=-2 for row in plan)
    with (dest/'archives.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*[work/(k+'.archive') for k in libs]],stdout=f,stderr=f,check=True)
    (dest/'archive-hashes.json').write_text(json.dumps({k:sha(work/(k+'.archive.bin')) for k in libs},indent=2))
    print(label,len(plan),len(libs))
basic=['current','signed','tagged','air','msl']
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op=='pilot':run('pilot',basic,diag(),7,32)
        elif op=='six':
            run('six',basic+['direct'],diag(),9,32,modes=(0,1,5),chains=(1,3))
        elif op in ['full','split']:
            split=op=='split'
            run(op,basic+['direct'],list(sorted(inputs(),reverse=split)),7,32,split=split,reverse=split)
        elif op=='binding':
            run(op,['current','tagged','msl','direct','heap','texture','texturef'],diag(),9,32,modes=(0,1,5),chains=(1,3))
        elif op in ['heapall','heapsplit']:
            split=op=='heapsplit'
            run(op,['current','heap','texture','texturef'],sorted(inputs(),reverse=split),7,32,split=split,reverse=split)
        else:raise ValueError(op)
