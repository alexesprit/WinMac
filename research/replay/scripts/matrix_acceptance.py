"""Measure fallback cost versus admission fraction with pre-existing real proofs."""
from matrix_descriptors import *
tested=['sge08','mxe08','sgq08','mpq16','mpv16']
keys0=['fp16','duplicate']+[v[:3]+str(n)+v[3:]for v in tested for n in range(6)]
def fraction_code(tag):
    t=code(tag)
    pos=t.index('static int probe_code(')
    t=t[:pos]+(src/'matrix_acceptance.inc').read_text()+t[t.index('static void evidence(',pos):]
    pos=t.index('       struct admission copy=proof[')
    t=t[:pos]+'''       struct admission copy=probe_code(names[v],h,j)?previous[j]:proof[j];
       check(copy.test==0,@"only real entries");
'''+t[t.index('       NSUInteger offset=',pos):]
    t=once(t,'int code=probe_code(names[v],j);','int code=probe_code(names[v],h,j);')
    t=once(t,' BOOL use_guard=v>=6;',' BOOL use_guard=v>=2;')
    t=once(t,'        prepare_proof(h,j,&proof[j]);','''        prepare_proof(h,j,&proof[j]);
        preparePrevious(h,j);''')
    t=once(t,'    id<MTLFunction> f=[lib newFunctionWithName:entry];','''    if(v>=2)entry=[entry stringByReplacingCharactersInRange:NSMakeRange(3,1) withString:@""];
    id<MTLFunction> f=[lib newFunctionWithName:entry];''')
    t=once(t,' routes=buf(16*33);',' complementRank=reverse;\n routes=buf(16*33);')
    start=t.index('static int scaleFor(')
    t=t[:start]+'''static int scaleFor(int v,int h){
    return v<2?1:(h?32:64)/atoi(names[v]+4);
}
'''+t[t.index('static MTLSize shapeFor(',start):]
    return t
def study_rates(task,tag,label,*args):
    if label=='build':
        host(task,tag+'accept',fraction_code(tag))
        return
    link(task,tag,label,keys0)
    adapt(execute,source=lambda:fraction_code(tag))(task,label,tag,*map(int,args),keys=keys0,driver=tag+'accept')
    d=raw/label;summary=[];reverse=int(args[-1])
    records=rows(d/'medians.csv')
    lookup={(int(q['h']),q['variant']):q for q in records}
    for row in (d/'load.log').read_text().splitlines():
        if not row.startswith('decisions,'):continue
        _,h,v,*parts=row.split(',')
        h=int(h);n=int(v[3]);total=33 if h else 15
        count=(n*total+2)//5
        active=[j for j in range(total)if ((total-1-7*j if reverse else 7*j)%total)<count]
        assert len(active)==count and list(map(int,parts))==[count,total-count,0,0,0,0]
        rec=lookup[h,v]
        us=float(rec['gpu']);ref=float(lookup[h,'fp16']['gpu'])
        mix=Counter([([9,21,30][j%3]if h else 128 if j<12 else 32)for j in active])
        summary.append([h,v[:3]+v[4:],n,count,total,round(count/total,4),str(sorted(mix.items())),
                        ref,us,rec['paired'],rec['wins'],rec['cpu'],int(us<ref)])
    assert len(summary)==90
    save(d/'accept.csv','h variant step admitted count fraction mix ref gpu paired wins cpu faster',summary,task)
    allref={(q['h'],q['j']):q['digest']for q in rows(raw/'taggedI/outputs.csv')if q['kernel']=='fp16'}
    got=rows(d/'outputs.csv')
    assert len(got)==32*81 and all(q['digest']==allref[q['h'],q['j']]for q in got)
    for h in range(3):
        for v in tested:
            sel=[q for q in summary if q[0]==h and q[1]==v]
            print(h,v,'baseline %.1f'%sel[0][7],' '.join('%.1f'%q[8]for q in sel))
if __name__=='__main__':study_rates(*sys.argv[1:])
