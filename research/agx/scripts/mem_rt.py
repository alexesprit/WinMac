"""Cross-check actual ABI and descriptor census. Never modify a game-derived object."""
from mem_fields import *
import spill_view as sw,nt_align as nt,cohort as co
def root_ir(h,arm):
    direct=arm=='direct'
    path=co.root/'direct/artifacts/rt'/(h+'-rt-final.ll') if direct else co.file(h,'-typed.original.ll')
    text=path.read_text()
    param,=re.findall(r'^!\d+ = !\{i32 (\d+), !"air.indirect_buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2,',text,re.M)
    if direct:
        assert param=='1' and text.count('i8 addrspace(2)* %root, <3 x i32> %group')==1
        roots={'%root'}
    else:
        roots=set(re.findall(r'^  (%\d+) = bitcast %struct\.top_level_global_ab addrspace\(2\)\* %'+param+r' to i8 addrspace\(2\)\*$',text,re.M))
    picks=[(v,w) for v,w in re.findall(r'^  (%[-.$\w]+) = getelementptr (?:inbounds )?i8, i8 addrspace\(2\)\* (%[-.$\w]+), i64 32$',text,re.M) if w in roots]
    casts=re.findall(r'^  (%[-.$\w]+) = bitcast i8 addrspace\(2\)\* (%[-.$\w]+) to \S+ addrspace\(1\)\* addrspace\(2\)\*$',text,re.M)
    loads=set(re.findall(r'^  %[-.$\w]+ = load \S+ addrspace\(1\)\*, \S+ addrspace\(1\)\* addrspace\(2\)\* (%[-.$\w]+), align 8',text,re.M))
    full=[v for v,u in casts if v in loads and any(w==u for w,_ in picks)]
    return [sha(path),param,len(roots),len(picks),len(full)]
def summarize(task):
    data=[];stages=[];pairs=defaultdict(dict)
    for group,h,path in sw.originals():
        family,arm=group.split('-')
        key=h+('-direct' if arm=='direct' else '')
        ir=root_ir(h,arm)
        panel=[('device',path,pp.info)]+[(tag,co.base(key)/(key+'-'+tag+'.obj'),fn) for tag,fn in [('g17g',nt.g17g),('g17s',pp.info)]]
        for tag,p,fn in panel:
            d=fn(p);b=d['__GPU_METADATA']
            items=[entry(b,t) for t in records(b)]
            f0,f1,f3,f14,*_=meta.decode(b)
            fives=[q for q in items if q[0]==5]
            assert len(fives)<=1 and all(q[1:3]==(2,2) and q[4]==8 for q in fives)
            if tag=='device':
                data.append([family,arm,h,*ir])
                original=items
                pairs[h][arm]=[family,len(fives),f1,f14,len(d['prefix']),len(d['main'])]
            stages.append([family,arm,h,tag,sha(p),sha(b),len(d['prefix']),len(d['main']),f0,f1,f3,f14,len(fives),
                           fives[0][3] if fives else -1,int(original==items),json.dumps(items)])
    save(logs/'rt-abi.csv','family arm hash ir param roots address load',data,task)
    save(logs/'rt-stages.csv','family arm hash target object metadata prefix main f0 f1 f3 f14 five destination same records',stages,task)
    joined=[]
    for h,arms in pairs.items():
        a,b=arms['msc'],arms['direct']
        assert a[0]==b[0]
        joined.append([a[0],h,*a[1:],*b[1:]])
    save(logs/'rt-pairs.csv','family hash msc f1 f14 prefix main direct direct_f1 direct_f14 direct_prefix direct_main',joined,task)
    print('root',Counter((a[1],a[-1]) for a in data),'rejected',sum(a[-1]==0 for a in data))
    print('records',Counter((a[3],a[14]) for a in stages))
    print('pairs',Counter((a[0],a[2],a[7]) for a in joined))
if __name__=='__main__':summarize(sys.argv[1])
