"""Paired edit hypothesis for exactly one Resolve graph, 1-indexed in AIR order."""
from elementary_segments import *
links={127:44,128:48}
def paired(path,stage):
    raw,native,c,folder,compile=unit('9a6eb0b35e956927',path,stage)
    assert len(c)==164
    for i,j in links.items():assert c[i-1][2]==c[j-1][2]
    tests=[('pair'+str(i),lambda x,i=i,j=j:x in (i,j)) for i,j in links.items()]
    tests+=[('both',lambda i:i in links or i in links.values())]
    tests+=[(label,lambda i,select=bit:select(links.get(i,i))) for label,bit in rounds(len(c))]
    result={};report=[]
    for tag,mask in tests:
        key='code-all' if tag=='all' else 'pair-'+tag
        b=compile(key,edits(raw,c,mask))
        dif=changes(native,b)
        expected=Counter(names[m[2]] for i,m in enumerate(c,1) if mask(i) and i not in links)
        clean=len(native)==len(b) and all(j%2==0 and {l,z}=={164,165} for j,l,z in dif)
        ok=clean and Counter(l for _,l,_ in dif)==expected
        print(path,tag,len(dif),sum(expected.values()),len(b)-len(native),ok,flush=True)
        report.append([tag,len(dif),len(b)-len(native),int(ok),digest(b)])
        if not ok:break
        result[tag]={j for j,_,__ in dif}
    if stage!='audit':
        with (folder/'paired.csv').open('w') as out:
            w=csv.writer(out);w.writerow('test changes length clean sha'.split());w.writerows(report)
    if not ok:return
    assert result['pair127']|result['pair128']==result['both']
    assert result['all']==set.union(*result.values())
    sites=[]
    for off in sorted(result['all']):
        code=sum((off in result['bit'+str(b)])<<b for b in range(8))
        assert code in range(1,165) and code not in links
        for tag,bit in tests:assert bool(bit(code))==(off in result[tag]),(code,off,tag)
        m=c[code-1];assert names[m[2]]==native[off]
        sites.append(['+'.join(q[1] for j,q in enumerate(c,1) if links.get(j,j)==code),code,m[2],off,native[off-6:off+4].hex()])
    assert len(set(z[1] for z in sites))==len(sites)==162
    if stage!='audit':
        with (folder/'map.csv').open('w') as out:
            w=csv.writer(out);w.writerow('name index op selector context'.split());w.writerows(sites)
    else:
        assert list(csv.reader((folder/'map.csv').open()))[1:]==[list(map(str,q)) for q in sites]
        assert list(csv.reader((folder/'paired.csv').open()))[1:]==[list(map(str,q)) for q in report]
if __name__=='__main__':
    for path in sys.argv[1].split(','):paired(path,sys.argv[2])
