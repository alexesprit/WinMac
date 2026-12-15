"""Negative graph and binding tests, plus a private certified replay selector."""
from owners import *
from ssa_views import View,save
from ssa import llvm, library
import re
from ssa_runs import diag,inputs
from ssa_audit import compare,audit
import json,os,subprocess as sp
variants=['current','tagged','owner']
binary=d/'bench-owners'
def tries(h):
    text=program(h)
    backend=Backend(text,'inline')
    rows=backend.rows
    keys=[i for i,q in enumerate(rows) if q[3:4]==['dx.op.bufferStore.f32']]
    reads=[i for i,q in enumerate(rows) if q[3:4]==['dx.op.bufferLoad.f32'] and backend.kind(q[5])==4106]
    def const(ty,n):return next(k for k,v in backend.defs.items() if v==[ty,'int',str(n)])
    zero=const('i32',0);one=const('i32',1)
    def alter(changes):
        result=[row[:] for row in rows]
        for i,field,item in changes:result[i][field]=item
        return text.splitlines()[0]+'\n'+'\n'.join(' '.join(row) for row in result)
    # All mutations are offline. They are never serialized into a library.
    yield 'duplicate',alter([(i,6,zero) for i in reads+keys]),'collision'
    yield 'different coordinate',alter([(keys[0],6,zero)]),'unmatched'
    yield 'partial store',alter([(keys[0],-1,one)]),'partial'
    yield 'unknown call',alter([(reads[0],3,'dx.op.missing')]),'missing'
    yield 'wrong opcode',alter([(reads[0],4,one)]),'bufferLoad'
    yield 'status',alter([(next(i for i,q in enumerate(rows) if q[2:3]==['extract']),4,'4')]),'status'
    yield 'sampler',alter([(next(i for i,q in enumerate(rows) if q[3:4]==['dx.op.createHandleFromHeap']),6,one)]),'sampler'
    yield 'unknown barrier',alter([(next(i for i,q in enumerate(rows) if q[3:4]==['dx.op.barrier']),5,one)]),'barrier'
    i=next(i for i,q in enumerate(rows) if q[3:4]==['dx.op.rawBufferLoad.f32'])
    yield 'gap load',alter([(i,8,const('i32',2))]),'raw mask'
    phi=next(i for i in range(reads[0]-1,0,-1) if rows[i][2:3]==['phi'])
    # A back edge from the final block to the access region must fail.
    cut=next(q[1] for q in reversed(rows[:phi]) if q[0]=='block')
    yield 'cycle',text.rsplit('ret',1)[0]+'br '+cut+'\n','recurring'
    # Address tainted by a computed value that is not one of the permitted sources.
    load=next(q[0] for q in rows if q[2:3]==['load'])
    yield 'LDS address',alter([(reads[0],6,load),(keys[0],6,load)]),'unknown value'
    yield 'not compute',text.replace('compute ','fragment ',1),''
    yield 'wrong ABI',text.replace(' 32\n',' 16\n',1),'root ABI'
def negatives():
    with (r/'owner-negatives.csv').open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow(['h','test','rejection'])
        def reject(h,name,reason,fn):
            try:fn()
            except Unsupported as e:
                assert reason in str(e),(name,reason,e)
                w.writerow([h,name,e.args[0] if e.args else 'unsupported'])
            else:raise AssertionError(name)
        for h,m,k,n,s in diag():
            args=case(h,m,k,n,s)
            for name,mut,why in tries(h):
                reject(h,name,why,lambda:Owners(Backend(mut,'inline')).check(*args))
            p=graph(h)
            for idx,value,why in [(1,(2,2,2),'collision'),(4,1,'range'),(2,2097151,'roles'),(3,('output','read','read','params'),'alias')]:
                changed=list(args);changed[idx]=value
                reject(h,'parameter'+str(idx),why,lambda:p.check(*changed))
            for slot in [0,39,4096]:
                assert len(p.check(*case(h,m,k,n,s,slot)))==m*n//(1 if h==1 else 4)
    print('negative graph and binding checks passed')
def files():
    return [binary,d/'bench-owners.m',d/'dispatches.inc',*[d/f'h{h}-both.ssa' for h in range(3)],
            *[work/f'h{h}-{name}.metallib' for h in range(3) for name in variants]]
def hashes():return {f.name:sha(f) for f in files()}
def build():
    # Independently regenerate each specialization after computing the proof.
    sweep()
    entries=[]
    for record in csv.DictReader((r/'module-owners.csv').open()):
        h,m,k,n,s,slot,gx,gy,t=list(map(int,list(record.values())[:9]))
        assert sha(d/f'h{h}-both.ssa')==record['sha']
        assert (t,gx,gy)==(8 if h else 16,*case(h,m,k,n,s)[1][:2])
        entries.append('{'+','.join(map(str,[h,m,k,n,s,slot,gx,gy,t]))+'}')
    (d/'dispatches.inc').write_text(',\n'.join(entries)+'\n')
    for h in range(3):
        prepare=lambda x,abi:View(x,abi,'thrpf',1 if h==1 else 4)
        before=(work/f'h{h}-viewthrpf.ll').read_text()
        generated=prepare(program(h),'inline').render()
        assert before==generated
        def compile_one():
            # Avoid llvmlite's default global context and cross-module type renaming.
            with llvm.create_context() as ctx:
                with llvm.parse_assembly(generated,context=ctx) as mod:
                    mod.verify()
                    pm=llvm.create_module_pass_manager()
                    pm.add_instruction_combining_pass()
                    pm.add_cfg_simplification_pass()
                    pm.add_gvn_pass()
                    pm.add_dead_code_elimination_pass()
                    pm.run(mod)
                    mod.verify()
                    return str(mod),library(mod.as_bitcode(),b'main')
        text,blob=compile_one()
        assert compile_one()==(text,blob)
        prev=(d/f'h{h}-viewthrpf-clean.ll').read_text()
        assert re.sub(r'(%struct\._texture_buffer_1d_t)\.\d+',r'\1',prev)==text
        (d/f'owner-{h}.ll').write_text(text)
        (work/f'h{h}-owner.metallib').write_bytes(blob)
        print(h,'normalized AIR identical, isolated repeat SHA',sha256(blob).hexdigest())
    s=(work/'bench-guard.m').read_text()
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    edit('static void reference(','''static BOOL approvedOwner(unsigned h, unsigned slot, const void *cfg,
                 int gx,int gy,int tx,int ty,int batch,const uint32_t *root,NSUInteger width) {
    static const unsigned valid[][9] = {
#include "dispatches.inc"
    };
    const uint32_t *p = cfg;
    uint32_t expected[8]={0,0,0,0,slot*32};
    if (p[0]!=4000 || p[1]!=8 || p[2]!=12 || p[3]!=0 || batch!=1 || tx!=ty ||
        width!=(h==1?262144:65536) || memcmp(expected,root,sizeof expected)) return NO;
    unsigned test[]={h,p[4],p[5],p[6],p[7],slot,gx,gy,tx};
    for (unsigned j=0;j<sizeof(valid)/sizeof(*valid);++j)
        if (!memcmp(test,valid[j],sizeof test)) return YES;
    return NO;
}
static void reference(''')
    geometry='''      tx = ty = h ? 8 : 16;
      gx = (m + 4 * tx - 1) / (4 * tx);
      gy = (n + 4 * ty - 1) / (4 * ty);
'''
    edit(geometry+'    } else {','    } else {')
    edit('      if (v==2) {',geometry+'      if (v==2) {')
    edit('        id<MTLComputePipelineState> choice=ps[h][ok?2:1];','''        id<MTLTexture> product=views[0];
        ok = ok && mode!=4 && mode!=7 && approvedOwner(h,slot,cfg.contents,gx,gy,tx,ty,batch,top.root,product.width);
        if (ok) {
          uint32_t altered[8]; memcpy(altered,cfg.contents,32);
          altered[0]++;
          check(!approvedOwner(h,slot,altered,gx,gy,tx,ty,batch,top.root,product.width),@"wrong base");
          check(!approvedOwner(h,slot,cfg.contents,gx+1,gy,tx,ty,batch,top.root,product.width),@"wrong grid");
          check(!approvedOwner(h,slot,cfg.contents,gx,gy,tx,ty,batch+1,top.root,product.width),@"wrong batch");
          probes+=3;
        }
        id<MTLComputePipelineState> choice=ps[h][ok?2:1];''')
    (d/'bench-owners.m').write_text(s)
    sp.run(['xcrun','clang','-O3','-ffp-contract=off','-fobjc-arc','-framework','Metal','-framework','Foundation',d/'bench-owners.m','-o',binary],check=True)
    (d/'selector.json').write_text(json.dumps(hashes(),indent=2))
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op=='negatives':negatives()
        else:raise ValueError(op)
