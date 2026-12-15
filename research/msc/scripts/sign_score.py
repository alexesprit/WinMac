"""Walk definitions from Exp in both textual forms. No requirement of adjacency."""
from sign_trace import *
import struct,collections
sys.path.insert(0,str(root/'agx/scripts'))
from corpus import extract
def save(path,fields,rows,mode):
    if mode=='audit':
        assert [list(x.values()) for x in read(report/path)]==[list(map(str,q)) for q in rows]
    else:
        with (report/path).open('w') as f:
            w=csv.writer(f);w.writerow(fields.split());w.writerows(rows)
def decode(stem,air):
    suffix='-typed.original.ll' if air else '.dxil.dis'
    code=(stage/(stem+suffix)).read_text()
    ops=dict(re.findall(r'^  %(\d+) = (.+)$',code,re.M))
    pattern=r'@air\.fast_exp2\.f32\(float %(\d+)\)' if air else r'@dx\.op\.unary\.f32\(i32 21, float %(\d+)\)'
    neg=r'^fneg float %(\d+)$' if air else r'^fsub float -0\.000000e\+00, %(\d+)$'
    ab=r'@air\.fast_fabs\.f32\(float %(\d+)\)' if air else r'@dx\.op\.unary\.f32\(i32 6, float %(\d+)\)'
    result=[]
    for name,op in ops.items():
        v=re.search(pattern,op)
        if not v:continue
        arg=v[1]
        n=re.search(neg,ops[arg])
        if n:arg=n[1]
        b=re.search(ab,ops[arg])
        if b:arg=b[1]
        result.append((name,arg,bool(n),bool(b)))
    return result
def match(h):
    return sorted([row for row in marks if row['hash']==h],key=lambda q:int(q['name']))
def intermediate(mode):
    rows=[]
    for h in keys:
        old,ref=reference(h)
        zero=label(h,0)
        assert sha(stage/(zero+'.metallib'))==ref['lib']
        assert sha(stage/(zero+'-typed.original.ll'))==ref['air']
        positive=[int(x['pc']) for x in read(report/'pcs.csv') if x['hash']==h and x['operation']=='v_exp_f32' and x['encoding']=='Vop1']
        assert all(i<min(which(h)) for i in positive)
        assert [r[0] for r in decode(zero,True)[-2:]]==[r['name'] for r in match(h)]
        for mask in range(16):
            name=label(h,mask)
            dx,ar=decode(name,False),decode(name,True)
            assert len(dx)==len(ar)==len(positive)+2
            for i,(pc,d,x) in enumerate(zip(positive+which(h),dx,ar)):
                k=i-len(positive)
                expected=(False,False) if k<0 else (not (mask>>k&1),bool(mask>>(k+2)&1))
                assert d[2:]==x[2:]==expected,(h,mask,i,d,x,expected)
                rows.append([h,mask,pc,*d[:2],*x[:2],*map(int,expected),sha(stage/(name+'.metallib'))])
    save('intermediate.csv','hash mask pc dxcall dxoperand aircall airoperand neg abs msc',rows,mode)
    print(len(rows),collections.Counter(tuple(r[-3:-1]) for r in rows))
if __name__=='__main__' and 'ir' in sys.argv:intermediate(sys.argv[1])
def native(h,mask,arch,mode):
    lib=stage/(label(h,mask)+'.metallib')
    desc=root/'agx/artifacts/elementary2'/h/'state.mtlp-json'
    if arch=='runtime':gpu=Path(str(lib)+'.archive')
    else:gpu=stage/(label(h,mask)+'-'+arch+'.gpu')
    obj=gpu.with_suffix('.bin')
    if mode!='audit' and not obj.exists():
        with (report/(gpu.name+'.log')).open('w') as log:
            if arch=='runtime':
                args=[a/'archive-panel',*reference(h)[1]['shape'].split('x'),lib]
            else:args=['metal-nt','-platform_version','macos','26.6','27.0','-arch','applegpu_'+arch,'-N',desc,lib,'-o',gpu]
            sp.run(args,check=True,stdout=log,stderr=log)
            extract(gpu)
    if arch!='runtime':
        assert struct.unpack_from('<I',gpu.read_bytes(),8)[0]=={'g17g':339,'g17s':355}[arch]
    return obj.read_bytes()
def digest(x):return hashlib.sha256(x).hexdigest()
def score(arch,mode):
    rows=[]
    for h in keys:
        control=native(h,0,arch,mode)
        original=reference(h)[1]['code']
        identity=digest(control)==original
        for mask in range(16):
            got=native(h,mask,arch,mode)
            expect=bytearray(control)
            for i,v in enumerate(match(h)):
                pc=int(v['pc'])
                if not identity:continue
                assert control[pc-6:pc+4].hex()==v['original']
                expect[pc+2]^=64*(mask>>i&1)
                expect[pc+3]^=128*(mask>>(i+2)&1)
                if mask==1<<i:assert digest(expect)==v['altered']
            diff=[f'{i}:{x^y:02x}' for i,(x,y) in enumerate(zip(got,control)) if x!=y]
            rows.append([arch,h,mask,int(identity),len(got)-len(control),len(diff),' '.join(diff[:6]),int(identity and got==expect),digest(got)])
    save(arch+'.csv','target hash mask baseline length_delta changes xors exact main',rows,mode)
    print(arch,len(rows),collections.Counter((x[3],x[7]) for x in rows))
if __name__=='__main__':
    for arch in sys.argv[2:]:
        if arch!='ir':score(arch,sys.argv[1])
