"""Reuse the strict four-library host with the CPU proof established in prefix_device."""
from loop_panel import *
class Archives:
    def __truediv__(self,key):
        return work/key if key.startswith('libraries-') else pd.replay.atlas/key
def pool(h):
    return {arm+'-'+k:lib(h,arm,k) for arm in routes for k in chains}
def proof(task,h,label,n):
    # Recheck both oracle traces and the independent read-count and path proof.
    check=pd.admit(h,label,n)
    row,=[v for v in rows(pd.dest/f'host-{label}-{n}.csv') if v['hash']==h]
    assert [h,*map(str,check)]==list(row.values())
    d=raw/check[0]
    if task=='run':d.mkdir(exist_ok=True)
    for filename in ['input.cfg','ref-290.bin','ref-292.bin','ref-294.bin']:
        p=pd.dest/check[0]/filename;q=d/filename
        if task=='run' and not q.exists():shutil.copyfile(p,q)
        assert sha(p)==sha(q)
    return check
def launch(task,h,label,n,order,admit):
    env=dict(vars(pd),Archives=Archives,base=work,dest=raw,pool=pool)
    fn=FunctionType(pd.submit.__code__,env)
    data=fn(task,h,label,n,order,admit)
    assert len(data)==4
    for r in data:
        assert r[5]==r[8]==r[13]==0 and r[7]==admit[8] and r[10]==admit[9]
    return data
def compare(h,label,order,folder,refs):
    meta=json.loads((folder/'run.json').read_text())
    samples=rows(folder/'device.csv')
    def times(tag):
        return {int(x['trial']):float(x['us']) for x in samples if int(x['trial']) and meta['libs'][int(x['index'])]==tag}
    for k,a,b in [('stock','stock-closed','stock-lsr'),('prefix','prefix-closed','prefix-lsr'),
                  ('guard','stock-closed','prefix-closed'),('stack','stock-lsr','prefix-lsr'),
                  ('combined','stock-closed','prefix-lsr')]:
        x=times(a);y=times(b)
        assert len(x)==11 and x.keys()==y.keys()
        delta=[100*(y[i]/x[i]-1) for i in x]
        u=median(x.values());v=median(y.values())
        yield [h,label,k,order,a,b,refs[2],refs[3],refs[7],u,v,round(median(delta),5),round(100*(v/u-1),5),
               sum(z<0 for z in delta),min(delta),max(delta),sha(folder/'device.csv')]
def run(task,label,stage='both',size=20):
    records={1:[],256:[]};effects=[]
    for i,h in enumerate(targets[:size]):
        for n in {'probe':[1],'time':[256],'both':[1,256]}[stage]:
            refs=proof(task,h,label,n)
            for order in ['check'] if n==1 else ['a','b']:
                data=launch(task,h,label,n,order,refs)
                records[n].extend([[h,order,*v] for v in data])
                if n==256:effects.extend(compare(h,label,order,raw/data[0][0],refs))
        print(h[:4],label,*[round(v[11],2) for v in effects[-10:] if v[2] in routes],flush=True)
    if size!=20:return
    for n,items in records.items():
        if items:
            fields=' '.join(pd.replay.typed_device.fields[:14 if n==1 else None])
            save(raw/f'{label}-{n}.csv','hash order '+fields,items,task)
    if effects:
        save(raw/f'{label}-pairs.csv','hash case contrast order src dst active visits saved src_us dst_us change ratio wins min max sha',effects,task)
if __name__=='__main__':
    task,mode,*labels=sys.argv[1:]
    assert task in ("run","audit") and labels
    for label in labels:run(task,label,mode)
