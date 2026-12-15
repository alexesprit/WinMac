"""Map synchronized coefficient selections on the retained CPU-checked Resolve region."""
from pathlib import Path
import csv,re,sys
top=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(top/'rt/scripts'))
import slice_build as sb
import slice_memory as sm
from traversal import Graph,names,var
dest=top/'air/artifacts/rows'
log=top/'air/raw/rows'
for folder in dest,log:folder.mkdir(exist_ok=True)
header='%slice53749'
index='%slice53751'
exitblock='%slice53837'
token=r'(%[-.\w]+)'
def replace(s,edits):
    return names.sub(lambda m:edits.get(m[0],m[0]),s)
def table(text,refs):
    g=Graph(text,True);kills=set();arms={};comparisons={}
    for v in g.lines[header]:
        s=g.s[v]
        if m:=re.fullmatch('icmp eq i32 '+index+r', (\d+)',s):
            comparisons[v]=int(m[1])
            kills.add(v)
        if m:=re.fullmatch('select i1 '+token+', i32 '+token+', i32 '+token,s):
            if m[1] in comparisons:
                arms[v]=(comparisons[m[1]],m[2],m[3])
                kills.add(v)
    assert len(comparisons)==7 and len(arms)==28
    ends=sorted(set(arms)-{t[2] for t in arms.values()})
    assert len(ends)==4
    assert all(g.users[k]<=kills for k in kills-set(ends))
    assert all(g.block[u]==header for k in ends for u in g.users[k])
    cols={};rows=[]
    for k in ends:
        col={}
        v=k
        while v in arms:
            n,src,v=arms[v]
            assert n not in col
            col[n]=src
        col[0]=v
        assert sorted(col)==list(range(8))
        cols[k]=col
    assert len(set(v for c in cols.values() for v in c.values()))==32
    channels={}
    for k,col in cols.items():
        for i,src in sorted(col.items()):
            base,align,count,low,high,stride=refs[src]
            channel=(low-160-32*i)//4
            assert (base,align,count,stride)==(80,4,248,512) and 0<=channel<4
            assert (low,high)==(160+32*i+4*channel,160+32*i+4*channel+247*512)
            assert channels.setdefault(k,channel)==channel
            assert re.fullmatch(r'load i32, i32 addrspace\(1\)\* '+var+', align 4',g.s[src])
            outside=len(g.users[src]-kills)
            rows.append([k,channel,i,src,low,high,outside])
            if i:assert not outside
    assert sorted(channels.values())==[0,1,2,3]
    # Rows after seven must use the original fallback. Check actual select
    # ordering for every loop index through and including the safety cap.
    for k in cols:
        for n in range(1,16385):
            cur=k
            while cur in arms:
                value,yes,no=arms[cur]
                cur=yes if n==value else no
            assert cur==cols[k][n if n<8 else 0]
    first=next(v[0] for k,v in cols.items() if channels[k]==0)
    address,=names.findall(g.s[first])
    assert g.block[address]=='%slice53689'
    return g,kills,cols,channels,address,rows
def model(mode):
    original,g,body,inner=sm.subject()
    bounds={sb.rename(v):rec for v,*rec in sm.bounds(g,body,inner)}
    models={}
    for k in 'union','lane':
        text=(sm.slice_dir/(k+'.ll')).read_text()
        if k=='union':sb.certify(original,text)
        else:
            alt,n=sb.rewrite(models['union'][0],'lane')
            assert len(n)==1
            def normalized(s):return [l.split(';')[0].rstrip() for l in s.splitlines() if l.strip()]
            assert normalized(alt)==normalized(text)
        models[k]=(text,*table(text,bounds))
    data=models['union'][-1]
    assert models['lane'][-1]==data
    path=log/'layout.csv';head='result column index source min max other_users'.split()
    if mode=='run':
        with path.open('w') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(data)
    else:
        assert mode=='audit' and [head,*[list(map(str,x)) for x in data]]==list(csv.reader(path.open()))
    print(len(data),'words',len(data)*248,'checked addresses,',sum(x[-1]>0 for x in data),'also used elsewhere')
    return models
if __name__=='__main__':model(sys.argv[1])
