"""Independent M5 differential kernels. Reuse study/probe.m and its extractor."""
import csv,hashlib,math,struct,itertools,subprocess as sp,sys,os
from corpus import a,base,template,extract,bits
out=a/'operands'
out.mkdir(exist_ok=True)
exe=out/'signed-probe'
def build():
    code=(a/'probe.m').read_text()
    old='        memset(output.contents, 0xcc, output.length);'
    assert code.count(old)==1 and 'MTLPipelineOptionFailOnBinaryArchiveMiss' in code
    code=code.replace(old,'''        check(fread(values, sizeof(float), 64*3, stdin)==64*3, @"fixture", nil);
'''+old)
    (out/'signed-probe.m').write_text(code)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',out/'signed-probe.m','-o',exe],check=True)
def sign(k):return -1 if k else 1
datasets={
    'whole':[(sign(i&1)*(i+1),sign(i&2)*(2+5*i%13),sign(i&4)*(3+7*i%11)) for i in range(64)],
    'dyadic':[(sign(i&8)*(i+1)/16,sign(i&4)*(1+7*i%23)/8,sign(i&1)*(2+9*i%17)/16) for i in range(64)],
    'lanes':[(1+(i*13)%61,2+(i*3)%17,3+(i*5)%13) for i in range(64)]
}
def packed(k):
    return b''.join(struct.pack('<3f',*t) for t in datasets[k])
def outputs(f,vals):
    result=[]
    for i,args in enumerate(vals):
        words=list(f(i,*args))
        result.extend([int(w)&0xffffffff for w in words]+[0xcccccccc]*(8-len(words)))
    return struct.pack('<512I',*result)
def cases(test=False):
    for h,prefix in ((False,'f'),(True,'h')):
        view='ushort' if h else 'uint'
        train=('012','021','120','102')
        extra=[''.join(v) for v in itertools.product('012',repeat=3) if ''.join(v) not in train]
        for idx in (extra if test else train):
            for n in range(4):
                def operand(j):
                    return ('-' if (j==0 and n&1) or (j==2 and n&2) else '')+('hjk' if h else 'abc')[int(idx[j])]
                expr='fma('+','.join(operand(k) for k in range(3))+')'
                def expect(i,*args,n=n,idx=idx,h=h):
                    x,y,z=[args[int(k)] for k in idx]
                    return [bits(math.fma(x*sign(n&1),y,z*sign(n&2)),h)]
                if len(set(idx))==3:yield prefix+idx+str(n),'out[8*i]=as_type<'+view+'>('+expr+');',expect
                # Keep the load order observable with the same extra stores.
                def saved(i,*args,fn=expect):return fn(i,*args)+list(map(bits,args))
                yield prefix+'s'+idx+str(n),'out[8*i]=as_type<'+view+'>('+expr+'); out[8*i+1]=as_type<uint>(a); out[8*i+2]=as_type<uint>(b); out[8*i+3]=as_type<uint>(c);',saved
def check(program,arc,data,expect,mode='load',save=None):
    got=sp.check_output([exe,out/(program+'.metal'),'test','0',arc,mode],input=packed(data))
    if save:save.write_bytes(got)
    expected=outputs(expect,datasets[data])
    if got!=expected:
        diff=[(i,f'{x:08x}',f'{y:08x}') for i,(x,y) in enumerate(zip(memoryview(got).cast('I'),memoryview(expected).cast('I'))) if x!=y]
        raise AssertionError((program,arc.stem,data,len(diff),diff[:6]))
    return hashlib.sha256(got).hexdigest()
def generate(probes,keys=('whole','dyadic'),label='fma'):
    build()
    for k in keys:(out/(k+'.input')).write_bytes(packed(k))
    with (base/'raw'/(label+'-corpus.csv')).open('w',buffering=1) as fp:
        log=csv.writer(fp)
        log.writerow(['name','bytes','hash',*keys])
        for name,source,f in probes:
            (out/(name+'.metal')).write_text(template.replace('// BODY',source))
            arc=out/(name+'.archive')
            hashes=[check(name,arc,d,f,'load' if i else 'write',out/(name+'.'+d+'.out')) for i,d in enumerate(keys)]
            main=extract(arc)
            log.writerow([name,len(main),hashlib.sha256(main).hexdigest(),*hashes])
            print(name,len(main),flush=True)
def raw(k):return (out/(k+'.bin')).read_bytes()
def changes(x,y):return [(i,l,r) for i,(l,r) in enumerate(zip(x,y)) if l!=r]
def pairs(items):
    for x,y in itertools.combinations(items,2):
        left,right=raw(x),raw(y)
        if len(left)!=len(right):continue
        diff=changes(left,right)
        if not diff or len(diff)>10 or diff[-1][0]-diff[0][0]>=16:continue
        yield x,y,diff
if __name__=='__main__':
    test='--held' in sys.argv
    generate(cases(test),label='fma-held' if test else 'fma')
