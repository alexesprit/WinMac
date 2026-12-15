"""Differential one-group CPU model for whole-wave VCC tests."""
from halves_run import *
from halves import tree,os
import random,struct
data=root/'msc/raw/lock'
data.mkdir(exist_ok=True)
def build_host():
    s=(d/'halves.m').read_text().replace('root[]={input.gpuAddress,0,input.length};','root[]={constants.gpuAddress,0,constants.length};')
    s=s.replace('        uint64_t records[]=', '''        id<MTLBuffer> constants=[device newBufferWithLength:64 options:0];
        memset(constants.contents,0,64);
        [encoder useResource:constants usage:MTLResourceUsageRead];
        uint64_t records[]=''')
    (d/'lock.m').write_text(s)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',d/'lock.m','-o',d/'lock'],check=True)
def patterns(count):
    r=random.Random(23121)
    table=dict(zero=[0]*count,empty=[255]*count,single=[9]+[255]*(count-1),ramp=list(range(count)),
               reverse=[63-i for i in range(count)],high=[255]*32+list(range(count-32)),
               two=[9]*32+[22]*(count-32),repeat=[i%7 for i in range(count)],
               mixed=[r.randrange(100) for i in range(count)],random=[r.randrange(64) for i in range(count)])
    return table
def model(table,sites,looped,force):
    # Full VCC is zero only if nobody matches. All lanes execute the add.
    answer=0
    for k in range(64 if looped else 1):
        for j in range(sites):
            hit=(k^((13*j+9)&63)) in table
            if hit!=(j%2==1):answer+=j+1
        if force and k in table:answer+=32
    return answer
def run(inputs,result,keys=None):
    cache={}
    with (root/'msc/raw'/(result+'.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('id shape mode threads pattern sites barriers ballots tg_B main_B first middle full_model errors independent_errors half_errors guards reused hash'.split())
        for p in inputs:
            n=p.stem
            name,sites,looped,force,count,mode,*_=p.with_suffix('.label').read_text().split()
            t=int(count);sites=int(sites);looped=looped=='true';force=force=='true'
            lib=d/(n+'.metallib');arc=d/(n+'.archive')
            digest=hashlib.sha256(lib.read_bytes()).hexdigest()
            ref=cache.setdefault(digest,n)
            ll=(d/(n+'-typed.original.ll')).read_text()
            assert f'!"air.max_work_group_size", i32 {t}' in ll
            def calls(op):return sum('@air.'+op in x and 'call ' in x for x in ll.splitlines())
            items=patterns(t)
            if keys:items={k:items[k] for k in keys}
            for j,(key,table) in enumerate(items.items()):
                out=data/(ref+'-'+key+'.out')
                if n==ref:
                    proc=sp.run([d/'lock',lib,'main',count,arc,'load' if j else 'write'],input=struct.pack('<'+'I'*t,*table).ljust(768,b'\0'),stdout=sp.PIPE,stderr=sp.PIPE)
                    if proc.returncode:print(n,proc.stderr.decode()[:500]);proc.check_returncode()
                    if j==0:
                        main=extract(arc)
                        (data/(n+'.info')).write_text(f'{len(main)} {int(proc.stderr.splitlines()[-1])}')
                    out.write_bytes(proc.stdout)
                size,tg=(data/(ref+'.info')).read_text().split()
                got=out.read_bytes()
                assert len(got)==(t+1)*32
                words=memoryview(got).cast('I')
                guards=sum(v!=0xcccccccc for i,v in enumerate(words) if i%8 or i>=t*8)
                active=list(words[:-8:8])
                oracle=lambda m:model(m,sites,looped,force)
                full=oracle(table);bad=sum(x!=full for x in active)
                individual=sum(x!=oracle([table[i]]) for i,x in enumerate(active)) if not force else -1
                half=sum(x!=oracle(table[i//32*32:i//32*32+32]) for i,x in enumerate(active)) if not force else -1
                w.writerow([n,name,mode,t,key,sites,calls('wg.barrier'),calls('simd_ballot'),tg,size,active[0],active[32],full,bad,individual,half,guards,ref,hashlib.sha256(got).hexdigest()])
                if j==3 or guards or (bad and mode=='form=lockstep'):print(n,key,'full',full,'values',active[:2],active[32:34],'errors',bad,individual,half,guards,flush=True)
if __name__=='__main__':
    build_host()
    run(sorted(fixtures.glob('lock_*.dxil')),'lock')
