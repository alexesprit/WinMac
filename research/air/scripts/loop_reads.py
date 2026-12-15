"""Record slot 65 at the original CPU raw read, including every lane and backedge."""
from loop_oemit import *
import prefix_wcpu as wc
from collections import defaultdict
def program(which):
    return product/('read-'+which)
def build_reads(task):
    data=[]
    for name in ['walk-split','walk8-split']:
        exe=program(name)
        src=pt.base/(name+'.cpp');dst=exe.with_suffix('.cpp')
        marker='            logread(slot,U(off),4*d[2]);break;'
        s=pt.sibling.subst(src.read_text(),marker,r'''            if(slot==65)
                fprintf(stderr,"raw65 %u %u %u %u %u %u\n",grp,lane,k,U(off),d[2],v[0]);
'''+marker)
        if task=='run':
            dst.write_text(s)
            subprocess.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',pt.base,'-I',pt.cpu.home,
                            '-I',pt.cpu.dest,dst,'-o',exe],check=True)
        assert dst.read_text()==s
        data.append([name,sha(src),sha(dst),sha(exe)])
    save(obs/'trace-tools.csv','name source observed program',data,task)
def trace(task,h,label,source):
    exe=program('walk8-split' if pt.sibling.layout(h)==8 else 'walk-split')
    x=obs/(source.name+'-trace')
    meta=json.loads((source/'cpu.json').read_text())
    assert meta['n']==1 and meta['h']==h
    args=[exe,pt.cpu.home/(h+'.ops'),pt.cpu.home/(h+'.slots'),'7','1',x,'0',source/'control']
    for path in [*args[1:3],args[-1]]:assert meta['inputs'][str(path)]==sha(path)
    if task=='run' and not x.exists():
        x.mkdir()
        env=dict(os.environ,DEEP_CFG=str(source/'input.cfg'),WALK='1')
        for k in ('MASK_OWN','DIM_LANE','OWN_INNER'):env.pop(k,None)
        with (x/'cpu.log').open('w') as err,(x/'cpu.csv').open('w') as out:
            subprocess.run(args,env=env,stdout=out,stderr=err,timeout=60,check=True)
        (x/'tool').write_text(sha(exe))
    assert (x/'tool').read_text()==sha(exe)
    for key in ['cpu.csv','ref-290.bin','ref-292.bin','ref-294.bin']:assert sha(x/key)==sha(source/key)
    old=(source/'cpu.log').read_text()
    logs=(x/'cpu.log').read_text()
    assert old==re.sub(r'^raw65 .*\n','',logs,flags=re.M)
    events=wc.nad.lines(x,'raw65')
    assert len(events)==pd.access(old)[65][0] and all(q[0]==0 for q in events)
    return x,events
def host_ref(h,policy,label,edit):
    return sample('audit',h,label,1,'all' if edit else 'stock')[0]
def stream(task,h,label):
    proof,hits=prove(task,h,label,1)
    src=host_ref(h,'row',label,False)
    x,events=trace(task,h,label,src)
    ids={int(v[1:]):(b,j) for b,(_, *values) in sites(h,'stock').items() for j,v in enumerate(values)}
    lanes=defaultdict(list)
    for _,l,k,off,width,val in events:
        if k in ids:
            b,j=ids[k];assert width==1
            lanes[l].append((b,j,off,val))
    total=Counter()
    cols=[0xa3a3a3a3]*32768
    details=[]
    m=int(label.split('.')[-1])
    for l in range(32):
        z=wc.seed
        row=lanes[l]
        assert len(row)%5==0
        indices=Counter()
        for i in range(0,len(row),5):
            group=row[i:i+5]
            b=group[0][0];indices[b]+=1;idx=indices[b]
            assert [e[:2] for e in group]==[(b,j) for j in range(5)]
            assert [e[2] for e in group]==[4*(offset+4*idx) for offset in (397,398,399,400,420)]
            words=[e[3] for e in group]
            expected=[f(.25 if idx+1==m and '.count.' not in label else 2.)]
            expected+=([f((idx+1)*t) for t in [-1/32,1/64,-1/128,1/256]] if '.tag.' in label else [0]*4)
            assert words==expected,(words,expected)
            for v in [b,*words]:z=((z*16777619)^v)&0xffffffff
            total[b]+=1
            details.append([l,i//5,b,idx,*words,z])
        assert all(i==m-1 for i in indices.values())
        cols[128*l]=z
    assert [total[b] for b in sites(h,'stock')]==hits
    save(x/'sequence.csv','lane step block index x y z w scale digest',details,task)
    return struct.pack('<32768I',*cols),sum(hits),sha(x/'sequence.csv')
def check(task,h,label):
    data,count,sig=stream(task,h,label)
    fn=FunctionType(wc.host_run.__code__,dict(vars(wc),stem=stem,art=product,watch=obs,reference_path=host_ref))
    a,b=[fn(task,h,'row',label,edit) for edit in (False,True)]
    assert (a/'ref-290.bin').read_bytes()==(b/'ref-290.bin').read_bytes()==data
    assert sha(a/'ref-292.bin')==sha(b/'ref-292.bin') and sha(a/'input.cfg')==sha(b/'input.cfg')
    return [a.name,1,count,sha(a/'ref-290.bin'),sha(a/'ref-292.bin'),sha(a/'input.cfg')],sig
labels=['lit.fade.1','lit.fade.2','lit.fade.4','lit.fade.6','lit.count.4','early.fade.4','late.fade.4',
        'lit.tag.4','early.tag.4','late.tag.4']
if __name__=='__main__':
    task,op=sys.argv[1:]
    if op=='build':build_reads(task)
    else:
        data=[]
        for label in labels:
            p,sig=check(task,first,label)
            print(label,p[2],p[3][:10],flush=True)
            data.append([first,label,*p,sig])
        save(obs/'cpu.csv','hash label path groups events sha290 sha292 cfg sequence',data,task)

