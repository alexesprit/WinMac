"""Use independent header/exit witnesses and operand edits to audit candidate edges."""
from fma_reconcile import *
from distance import signature,distance
from distance_test import cases,outputs,datasets,out
def sign_tests():
    b=path('same').read_bytes()
    allops=[]
    with (raw/'distance-mul.csv').open('w') as f:
        w=csv.writer(f);w.writerow('tag delta shifted exact'.split())
        for i in range(64):
            p,=diffs(b,path(f'add{i:02}').read_bytes())
            op=(p+4,2,b'') if b[p]==131 else (p,3,b'\x02\x00')
            allops.append(op)
            t=path(f'mul{i:02}').read_bytes()
            changed=compare(b,t,[op],after=4)
            assert changed==(3 if op[2] else 0)
            w.writerow([i,len(t)-len(b),changed,True])
        t=path('mulall').read_bytes()
        changed=compare(b,t,allops,after=4)
        assert changed==3 and len(t)==len(b)+126
        w.writerow(['all',126,changed,True])
    print('64 products plus mulall exact after distance adjustment')
    # Reject an offline alteration anywhere in each of the three displaced records.
    n=0
    for pc,target in offsets(t):
        if pc>target or pc==78:
            for i in range(80):
                a=bytearray(t);a[pc+i//8]^=1<<(i%8)
                try:compare(b,bytes(a),allops,after=4)
                except AssertionError:n+=1
                else:raise AssertionError((pc,i))
    assert n==240
    print(n,'single-bit negative controls rejected')

def synthetic():
    ds=[]
    for batch in ['short','long','nested','verylong']:
        for name,_,fn in cases(batch):
            assert outputs(fn,datasets['lanes'])==(out/(name+'.lanes.out')).read_bytes()
            b=(out/(name+'.bin')).read_bytes()
            edges=list(offsets(b))
            assert len(edges)==(4 if batch=='nested' else 2)
            ends=[pc for pc in range(0,len(b),2) if b[pc:pc+4]==bytes.fromhex('3e03400e')]
            heads=[pc for pc in range(6,len(b),2) if b[pc-4:pc]==bytes.fromhex('9e60000e') or b[pc-6:pc]==bytes.fromhex('9e60012e0020')]
            assert sorted(t for pc,t in edges if pc<t)==ends
            assert sorted(t for pc,t in edges if pc>t)==heads
            for pc,goal in edges:
                assert (b[pc]&127)==(62 if pc<goal else 94)
                ds.append(goal-pc)
    print(len(ds),'synthetic edges',min(ds),max(ds))

def matrix():
    with (raw/'distance-matmul.csv').open('w') as f:
        w=csv.writer(f);w.writerow('program main forward backward inner_start inner_edge inner_distance outer_start outer_edge outer_distance'.split())
        for key in programs:
            b=bins(key,'original');e=list(offsets(b));back=[(i,j) for i,j in e if i>j]
            assert len(e)==16 and len(back)==2
            assert all(b[j-4:j]==bytes.fromhex('9e60000e') for i,j in back)
            w.writerow([key,len(b),14,2,*[k for i,j in back for k in [j,i,i-j]]])

def families():
    totals=defaultdict(Counter)
    with (raw/'distance-rt.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash family bytes forward backward exit_token header_token in_range'.split())
        for row in csv.DictReader((root/'rt/raw/series.csv').open()):
            h=row['hash'];d=root/'rt/artifacts'
            b=next((v/(h+'.metallib.archive.bin')).read_bytes() for v in [d,d/'series'] if (v/(h+'.metallib.archive.bin')).is_file())
            assert hashlib.sha256(b).hexdigest()==row['nativehash']
            edges=list(offsets(b))
            valid=sum(0<=j<len(b) for i,j in edges)
            fw=[j for i,j in edges if i<j];bw=[j for i,j in edges if i>j]
            assert len(fw)+len(bw)==len(edges) and all(b[i]&127==(62 if i<j else 94) for i,j in edges)
            exit_count=sum(b[j] in [62,94,190] and b[j+3]==14 for j in fw)
            head_count=sum(b[j-4:j-2]==bytes.fromhex('9e60') or b[j-6:j-4]==bytes.fromhex('9e60') for j in bw)
            w.writerow([h,row['family'],len(b),len(fw),len(bw),exit_count,head_count,valid])
            totals[row['family']].update(files=1,fw=len(fw),bw=len(bw),exits=exit_count,headers=head_count,valid=valid)
    for k,v in totals.items():print(k,v)
if __name__=='__main__':
    synthetic()
    sign_tests()
    matrix()
    families()
