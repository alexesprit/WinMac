"""Disentangle device, group and texture effects. Synthetic kernels only."""
from operands import *
import re,collections
from archive_ir import ir
flags={0:'mem_flags::mem_none',1:'mem_flags::mem_device',2:'mem_flags::mem_threadgroup',4:'mem_flags::mem_texture'}
def flag(n):return '|'.join(flags[j] for j in (1,2,4) if j&n) if n else flags[0]
def simple():
    def echo(i,a,b,c):return [bits(a)]
    for n in range(8):
        f=flag(n)
        for k,call in [('wg','threadgroup_barrier'),('sg','simdgroup_barrier')]:
            yield f'sy_{k}{n}',f'{call}({f}); out[8*i]=as_type<uint>(a);',echo
def atomic():
    def echo(i,a,b,c):return [bits(a)]
    for n in (1,2,4,7):
        for sc in ('device','threadgroup'):
            for order in ('seq_cst',):
                body=f'atomic_thread_fence({flag(n)},memory_order_{order}, thread_scope_{sc});'
                yield f'sy_f{n}{sc[0]}{order}',body+' out[8*i]=as_type<uint>(a);',echo
    for n in (1,2,3,4,5,6,7):
        body=f'atomic_thread_fence({flag(n)},memory_order_seq_cst, thread_scope_device); threadgroup_barrier({flag(0)});'
        yield f'sy_c{n}',body+' out[8*i]=as_type<uint>(a);',echo
def shared():
    for pattern in ['neighbor','pair','single','many']:
        for n in (2,3,6,7):
            for count in [1,2,5]:
                source='uint z=as_type<uint>(a);\n'
                for j in range(count):
                    arr=f'buf{j}';src=f'z+{31+j}u'
                    write,read={'neighbor':(f'{arr}[i]={src};','(i+33)&63'),
                        'pair':(f'if(!lane) {arr}[i/32]={src};','1-i/32'),
                        'single':(f'if(!i) {arr}[0]={src};','0'),
                        'many':(f'if((i&1)==0) {arr}[i/2]={src};','((i/2)+17)&31')}[pattern]
                    source+=f'threadgroup uint {arr}[64]; {write} threadgroup_barrier({flag(n)}); z={arr}[{read}];\n'
                source+='out[8*i]=z;'
                def expected(i,a,b,c,count=count,pattern=pattern):
                    lane=i
                    for j in range(count):
                        lane={'neighbor':(lane+33)&63,'pair':32 if lane<32 else 0,'single':0,'many':(2*(lane//2+17))&63}[pattern]
                    return [bits(datasets['lanes'][lane][0])+sum(range(31,31+count))]
                yield f'sy_t{n}_{pattern}_{count}',source,expected
def signatures(b):
    return [f'{i:x}:{b[i:i+6].hex()}' for i in range(0,len(b)-5,2) if b[i+2:i+4]==b'\0\x06' and b[i]&7==7]
def analyze(label):
    with (base/'raw'/(label+'-signatures.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('name size air native'.split())
        for row in csv.DictReader((base/'raw'/(label+'-corpus.csv')).open()):
            n=row['name'];b=raw(n)
            ll=ir(out/(n+'.archive'))
            calls=re.findall(r'call void @air\.([.a-z_]*(?:fence|barrier))\(([^)]*)',ll)
            w.writerow([n,len(b),' '.join(op+':'+','.join(re.findall(r'i32 (\d+)',args)) for op,args in calls),' '.join(signatures(b))])
if __name__=='__main__':
    label=sys.argv[1]
    if 'analyze' not in sys.argv:
        if label=='sync':generate(simple(),('whole','lanes'),label=label)
        if label=='atomic':generate(atomic(),('whole','lanes'),label=label)
        if label=='shared':generate(shared(),('lanes',),label=label)
    analyze(label)
