"""Independent signed-distance candidates on the six paths and all retained pairs."""
from water_archive import *
sys.path.insert(0,str(root/'agx/scripts'))
from distance import distance,offsets
def back(p):
    data=p.read_bytes()
    found=[(i,i+d,-d,data[i+d-6:i+d].hex(),data[i+d:i+d+4].hex())
           for m in re.finditer(rb'[\x5e\xde]',data) for i in [m.start()] if not i%2
           for d in [distance(data[i:i+10])] if d is not None and d<0]
    assert all(6<=j<i<len(data)-9 for i,j,*rest in found)
    if len(data)<2000 or p.name.startswith(focus):assert [(i,j) for i,j,*_ in found]==[(i,j) for i,j in offsets(data) if i>j]
    return found
def synth():
    seen={};e={}
    for table in ['synth','large']:
        lines=list(csv.DictReader((l/(table+'.csv')).open()))
        assert len(lines)==72
        for row in lines:
            n=int(row['choices']);k=row['path']
            p=l/row['panel']/f'd{n}-{k}.metallib.archive.bin'
            assert sha(p)==row['native']==seen.setdefault((n,k),sha(p))
            a=back(p)
            assert a==e.setdefault((n,k),a) and len(a)==int(k.startswith('stock'))
    assert len(seen)==36
    with (l/'edges-synth.csv').open('w') as stream:
        w=csv.writer(stream);w.writerow('choices path source target distance preceding following'.split())
        for (n,k),a in sorted(e.items()):
            assert seen[n,'post']==seen[n,'width']!=seen[n,'stock']
            w.writerow([n,k,*(a[0] if a else ['']*5)])
    print('36 synthetic mains in four separate runs each. Edges only in stock MSC and stock direct.')
def panel():
    for route in ('msc','direct'):
        data=list(csv.DictReader((l/(route+'-arch.csv')).open()))
        stats=Counter();spans=Counter();success=0
        with (l/(route+'-edges.csv')).open('w',buffering=1) as fp:
            w=csv.writer(fp);w.writerow('hash before after delta equal_prefix near_before near_after source target distance preceding following'.split())
            for r in data:
                name=r['name'];h=name[:16]
                if name.endswith('local'):continue
                x=file(h,'.metallib.archive.bin') if route=='msc' else direct/(h+'-rt.metallib.archive.bin')
                y=Path(str(lib(name,route))+'.archive.bin')
                orig=back(x);now=back(y);delta=len(orig)-len(now)
                assert sha(y)==r['native']
                prefix=sum(i[2]==j[2] for i,j in zip(orig,now))
                # Fitted screen, not an opcode signature. Check for collisions.
                def near(edges):
                    return [edge for edge in edges if 330<=edge[2]<=360 and edge[3].startswith('9e6001') and re.fullmatch('[0189]480013[01]',edge[4])]
                assert delta==1 and near(orig)==orig[-1:] and not near(now)
                w.writerow([h,len(orig),len(now),delta,prefix,len(near(orig)),len(near(now)),*(orig[-1] if orig else ['']*5)])
                stats[delta]+=1;success+=int(prefix==len(now) and delta==1)
                if orig:spans[orig[-1][2]]+=1
        assert stats=={1:124}
        print(route,stats,'exact previous spans',success,'last loop',spans.most_common(15),flush=True)
if __name__=='__main__':synth();panel()
