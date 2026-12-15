"""Run the independent per-lane digest on both WinMac forms before and after LSR."""
from loop_reads import *
def libs(h):
    return {a+'-'+k:product/(a+'-'+k+'.metallib') for a in routes for k in chains}
def compile_variants(task):
    records=[]
    for k,p in libs(first).items():
        a,mode=k.split('-')
        src=product/(stem(first,'row',a=='prefix')+'.metallib')
        trace=obs/(k+'.trace')
        t=p.with_suffix('.ll')
        if task=='run' and not p.exists():
            origin=src.read_bytes()
            bc,msg=invoke(unwrap(origin),mode)
            trace.write_bytes(msg)
            p.write_bytes(pack(origin,bc))
            t.write_text(typed(unwrap(p.read_bytes())))
        text=t.read_text()
        assert ('Running pass: LoopStrengthReducePass' in trace.read_text())==(mode=='lsr')
        if mode=='closed':
            signatures=edges(text)
            metadata=[line for line in text.splitlines() if line.startswith(('define ','!air.'))]
        assert edges(text)==signatures and metadata==[line for line in text.splitlines() if line.startswith(('define ','!air.'))]
        data=metrics(text)
        records.append([first,k,sha(src),sha(p),sha(t),sha(trace),*[data[x] for x in ['shl','lshr','phi','getelementptr']]])
    save(obs/'variants.csv','hash case original library typed trace shl lshr phi gep',records,task)
def native(task):
    archive=FunctionType(ac.archive.__code__,dict(vars(ac),logs=obs))
    records=[]
    for k,p in libs(first).items():
        record=archive(task,p,['32','1','1'])
        assert record[1:3]==[32,0]
        print(k,record[4:7],flush=True)
        records.append([first,k,sha(p),*record])
    assert len(set(x[6] for x in records))==4
    save(obs/'native.csv','hash case library archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj',records,task)
class Cache:
    def __truediv__(self,k):
        return product/k if k.startswith('libraries-') else pd.replay.atlas/k
def gpu(task):
    env=dict(vars(pd),Archives=Cache,pool=libs,dest=obs)
    submit=FunctionType(pd.submit.__code__,env)
    refs=rows(obs/'cpu.csv')
    records=[]
    for i,label in enumerate(labels):
        proof,sig=check('audit',first,label)
        assert [first,label,*map(str,proof),sig]==list(refs[i].values())
        way='audit' if (obs/f'series-{first[:4]}-{label}-1-check/run.json').exists() else task
        data=submit(way,first,label,1,'check',proof)
        for z in data:
            assert z[5]==z[8]==z[13]==0 and z[7]==proof[3] and z[10]==proof[4]
            records.append([first,label,proof[2],*z])
        print(label,proof[2],proof[3][:10],flush=True)
    save(obs/'gpu.csv','hash label events '+' '.join(pd.replay.typed_device.fields[:14]),records,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for step in steps:{'build':compile_variants,'native':native,'gpu':gpu}[step](task)

