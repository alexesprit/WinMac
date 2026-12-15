"""Differential against the locally pinned upstream decoder, and corpus checks."""
from lane_packed import *
import device_window as dw,lane_order
sys.path.insert(0,str(a/'tools/m5-agx-decoder'))
import isadb

def collection():
    yield from initial();yield from guarded();yield from training_set()
    yield from new_shapes();yield from unseen()
    for *_,e in controls():yield e
    for *_,e in lane_order.jobs():yield e
    yield from jobs();yield from vectors()

def sweep(task):
    rows=[];shapes=set()
    for e in collection():
        b=sections(e)['main'];c=windows(b)
        words=[(p,x) for p,x in c if x[6]==16]
        observed=list(dw.scan(b))
        assert [(q.offset,bytes.fromhex(q.form)) for q in observed]==words
        for q in observed:
            x=bytes.fromhex(q.form)
            shapes.add((x[4],x[5],x[7]))
            assert q.width==count(x)
            assert not dw.candidate(b,q.offset+1)
            assert not dw.candidate(b[:q.offset+7],q.offset)
            for k,mask in [(0,1),(1,4),(2,1),(3,1),(4,1),(6,16)]:
                z=bytearray(b);z[q.offset+k]^=mask
                assert not dw.candidate(z,q.offset)
        rows.append([e.name,len(c),len(words),len(c)-len(words),json.dumps(observed)])
    assert dw.shapes==shapes
    assert len(set(q[0] for q in rows))==len(rows)==681
    save(logs/'grid-decoded.csv','name raw hits skipped details',rows,task)
    print('candidates',sum(q[2] for q in rows),'refused',sum(q[3] for q in rows))
def comparison(task):
    rows=[]
    for e in vectors():
        b,pc,loc=candidate(e)
        f,last=list(dw.scan(b))
        assert last.offset==pc==f.offset+8
        old,n=isadb.decode_one(b,f.offset+4)
        addr,h=isadb.decode_one(b,pc)
        load,k=isadb.decode_one(b,pc+4)
        assert (addr['mnemonic'],h,addr['fields']['idx_mode'])==('m5_addr_gen',4,b[pc+3])
        assert (old['mnemonic'],n) in [('m5_load',10),('operand_word',2)]
        assert (load['mnemonic'],k) in [('m5_load',10),('operand_word',2)]
        if n==10:assert old['fields']['fmt_desc']==b[pc]
        if k==10:assert load['fields']['index_reg']==32
        assert last.index==loc+'xyzw'.index(e.name[-1])
        rows.append([e.name,f.offset,pc,f.offset+4+n,old['fields'].get('fmt_desc',''),addr['fields']['idx_mode'],load['fields'].get('index_reg',''),loc,last.index,last.destination,old['mnemonic'],load['mnemonic']])
    save(logs/'grid-g17g.csv','name first second reported_end fmt idx_mode index_reg producer actual_index result first_tag second_tag',rows,task)
    print('G17g table',sha(Path(isadb.__file__)),Counter((x[-2],x[-1]) for x in rows))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    sweep(task);comparison(task)
