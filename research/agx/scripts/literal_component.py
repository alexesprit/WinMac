"""Test exact modeled words where only a known uint value is observable."""
from literal_model import *
def execute_one(task,key,o,basis,slot,pc,value):
    name=label(o,basis)
    p=cases/(key+'.archive')
    x=from_case(o,basis);old=x['main']
    ref=bytearray(wide_source(o,basis)[1])
    val,=struct.unpack_from('<I',ref,4*slot)
    assert decode(readword(old,pc))==val
    assert val!=decode(value)
    assert value&~mask==readword(old,pc)&~mask
    body=substitute(old,pc,decode(value),value&~mask)
    assert readword(body,pc)==value
    original=(cases/(name+'.archive')).read_bytes()
    assert original.count(old)==1
    want=original.replace(old,body)
    if task=='run' and not p.exists():p.write_bytes(want)
    assert p.read_bytes()==want
    status,out,log=execute(task,key,[cases/(name+'.metal'),'test','0',p,'load'],reports,a/'probe')
    assert not status,log[:300]
    for i in range(64):struct.pack_into('<I',ref,(i*8+slot)*4,decode(value))
    check(out,ref,key)
    return [key,o,basis,slot,pc,val,decode(value),value.to_bytes(8,'little').hex(),sha(p),digest(out)]
def run_tests(task):
    data=[];by={}
    hits=rows(reports/'wide-hits.csv')
    for j,h in enumerate(hits):
        o,v,k,pc=h['op'],int(h['seed']),int(h['component']),int(h['pc'])
        fixed=int(h['fixed'],16)
        data.append(execute_one(task,f'component-{j:02d}',o,v,k,pc,fixed|encode(0x548b00ef)))
        if o=='wide5' and v==seed:by[fixed]=(o,v,k,pc)
    print('checked sites',len(data),flush=True)
    strings=sorted({q['predicted_bytes'] for q in rows(results/'field-model.csv')})
    for st in strings:
        value=int.from_bytes(bytes.fromhex(st),'little')
        data.append(execute_one(task,'bridge-'+st,*by[value&~mask],value))
    print('distinct modeled words',len(strings),flush=True)
    save(reports/'component.csv','key op seed component pc old new word archive out',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run_tests(task)
