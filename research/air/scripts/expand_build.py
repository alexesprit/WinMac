"""Test only the observed five-word row loop. No change outside private offline libraries."""
from mark_shapes import *
import loop_live,loop_device
area=work/'expand';log=raw/'expand'
for d in (area,log):d.mkdir(exist_ok=True)
def file(h,arm,mode):
    if mode=='orig':return lib(h,arm,'closed')
    if h==first and arm=='stock' and mode in hints:return path('intact',mode)
    return area/h/(arm+'-'+mode+'.metallib')
def from_ir(p):return p.with_suffix('.ll').read_text()
class Row:
    def __init__(self,text):
        self.text=strip(text);self.src=self.text.splitlines()
        self.offset={};self.plans=[]
        for i,line in enumerate(self.src):
            if line.endswith(':'):self.offset['%'+line[:-1]]=i
            if not line.startswith('  br i1 ') or not self.src[i-1].endswith(', 16384'):continue
            body=self.src[i-40:i+1]
            if not all(any(z.endswith(', '+str(base*4)) for z in body) for base in bases):continue
            assert self.src[i-41].endswith(':')
            head=re.fullmatch(r'  br i1 (%\S+), label (%\S+), label (%\S+)',line)[2]
            assert head in self.offset
            s='\n'.join(body)
            offsets=re.findall(r'^  %\S+ = add i32 (%\S+), (1588|1592|1596|1600|1680)$',s,re.M)
            assert len(offsets)==5 and len({k for k,v in offsets})==1
            assert body[1].startswith('  '+offsets[0][0]+' = shl i32 ') and body[1].endswith(', 4')
            base=re.findall(r'bitcast i8 addrspace\(1\)\* (%\S+) to float addrspace\(1\)\*',s)
            assert len(base)==5 and len(set(base))==1
            assert s.count(' = load ')==5 and s.count(', align 4')==5
            assert s.count(' = lshr exact i32 ')==5 and s.count(' = getelementptr float, float addrspace(1)')==5
            assert s.count('@air.fma.f32(')==3 and body[-2].startswith('  '+line.split()[2][:-1]+' = icmp ult i32 ')
            k='#'+str(i);self.offset[k]=i
            self.plans.append(dict(l=[k],head=head,latch='%'+self.src[i-41][:-1],base=base[0]))
        self.plans.sort(key=lambda x:self.offset[x['head']])
        assert len(self.plans) in [4,5] and len({s['head'] for s in self.plans})==len(self.plans)
    def emit(self,mode):return annotate(self,hints[mode],range(len(self.plans)))
def plan(task):
    data=[]
    for h in targets:
        for arm in routes:
            f=file(h,arm,'orig');q=Row(from_ir(f))
            assert len(q.plans)==len(la.sites(h,'stock' if arm=='stock' else 'all'))
            if h==first and arm=='stock':
                for k in hints:assert q.emit(k)==annotate(Plan(q.text),hints[k])
            for j,rec in enumerate(q.plans):
                data.append([h,arm,j,rec['head'],rec['latch'],rec['base'],q.offset[rec['l'][0]]+1,sha(f)])
    save(log/'plan.csv','hash arm index head latch source branch original',data,task)
    print('planned',len(data))
def build(task,mode):
    data=[]
    for h in targets:
        (area/h).mkdir(exist_ok=True)
        for arm in routes:
            orig=file(h,arm,'orig');p=file(h,arm,mode)
            plan=Row(from_ir(orig))
            b=assemble(plan.emit(mode))
            lib0=pack(orig.read_bytes(),b)
            if task=='run' and not p.exists():
                p.write_bytes(lib0);p.with_suffix('.ll').write_text(typed(b))
            assert p.read_bytes()==lib0 and unwrap(lib0)==b
            ir=from_ir(p);assert strip(ir)==strip(typed(b))
            assert ir.count('!llvm.loop !')==ir.count('distinct !{')==len(plan.plans)
            d=re.sub(r', !llvm.loop !\d+','',strip(ir))
            d='\n'.join([u for u in d.splitlines() if not (u.startswith('!') and ('distinct' in u or 'llvm.loop.unroll' in u))])
            assert d.strip()==plan.text.strip()
            data.append([h,arm,mode,len(plan.plans),sha(orig),sha(p),sha(p.with_suffix('.ll'))])
        print(mode,h[:4],flush=True)
    save(log/f'{mode}-ir.csv','hash arm variant sites original edited text',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for k in steps:
        if k=='plan':plan(task)
        else:build(task,k)
