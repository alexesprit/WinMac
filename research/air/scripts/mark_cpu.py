"""Evaluate each diagnostic at original WinMac SSA reads, before any AIR lowering."""
from mark_row import *
import loop_admit as la
from functools import cache
from collections import defaultdict
tool=rootmark/'offset-walk'
sourcecpp=product/'read-walk-split.cpp'
@cache
def blocks():
    plan=Plan(sources['probe'].with_suffix('.ll').read_text())
    ans=[]
    for cut in plan.plans:
        k,=[int(m[1]) for x in cut['l'] if (m:=re.fullmatch(r'xor i32 %[\w.]+, (551|555|1187|1361|1363)',plan.g.s[x]))]
        ans.append(k)
    assert ans==[555,551,1363,1361,1187]
    return ans
@cache
def keys(which,original_attempt=False):
    if which=='probe':
        q,=[v for v in rows(obs/'emit.csv') if v['tag']==stem(first,'row',False)]
        ans={k:z for k,*z in json.loads(q['watches'])}
        if not original_attempt:
            ssa=product/(q['tag']+'.ssa')
            assert sha(ssa)==q['ssa']
            nodes={int(k):v.split() for k,v in re.findall(r'^v(\d+) ([^\n]+)',ssa.read_text(),re.M)}
            def source(k):
                a=nodes[k]
                assert a[:3]==['i32','cast','Bitcast']
                b=nodes[int(a[3][1:])]
                assert b[:2]==['float','extract'] and b[3:]==['0']
                c=int(b[2][1:])
                assert nodes[c][:3]==['dx.types.ResRet.f32','call','dx.op.rawBufferLoad.f32']
                return c
            ans={k:[source(v) for v in ids] for k,ids in ans.items()}
    else:
        ans={k:[int(v[1:]) for v in vals] for k,(_, *vals) in la.sites(first,'stock').items()}
    assert set(ans)==set(blocks()) and len({v for z in ans.values() for v in z})==25
    return ans
def build(task):
    assert pt.sibling.layout(first)==6
    text=sourcecpp.read_text()
    marker='            W off=ins.op==OP_raw?b:W(b)*d[3]+field;'
    assert text.count(marker)==1
    body=text.replace(marker,marker+r'''
            if(slot==65 && ins.op==OP_raw) {
                static int delta[104096];
                static bool ready=false;
                if(!ready) {
                    const char *p=getenv("AIR_ROW_SHIFT");
                    assert(p);
                    while(*p) {
                        unsigned id;int change,length;
                        assert(sscanf(p,"%u=%d,%n",&id,&change,&length)==2);
                        assert(id<104096 && change>=-64 && change<=4096 && !delta[id]);
                        delta[id]=4*change;
                        p+=length;
                    }
                    ready=true;
                }
                assert(k<104096);
                if(delta[k]) {
                    assert(d[2]==1 && off<=65532 && (long long)off+delta[k]>=0);
                    off=(long long)off+delta[k];
                }
            }''')
    dest=tool.with_suffix('.cpp')
    if task=='run' and not tool.exists():
        dest.write_text(body)
        subprocess.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',pt.base,'-I',pt.cpu.home,
                        '-I',pt.cpu.dest,dest,'-o',tool],check=True)
    assert dest.read_text()==body
    save(logmark/'cpu-keyed-tool.csv','original modified binary blocks intact probe',
         [[sha(sourcecpp),sha(dest),sha(tool),json.dumps(blocks()),json.dumps(keys('intact')),json.dumps(keys('probe'))]],task)
def changes(tag,pattern=patterns):
    return {k:((0,)*5 if tag=='control' or str(i) not in tag[1:] else pattern[tag[0]]) for i,k in enumerate(blocks())}
def cpu_path(which,tag,label):return logmark/f'calls-{which}-{tag}-{label}'
def invoke(task,which,tag,label,pattern=patterns):
    probe=which=='probe'
    src=host_ref(first,'row',label,False)
    base=product/stem(first,'row',False) if probe else pt.cpu.home/first
    shifts=changes(tag,pattern)
    edit=''.join(f'{key}={delta},' for k,ids in keys(which).items() for key,delta in zip(ids,shifts[k]) if delta)
    p=cpu_path(which,tag,label)
    args=[tool,base.with_suffix('.ops'),base.with_suffix('.slots'),'7','1',p,'0',src/'control']
    cfg=src/'input.cfg'
    data=dict(args=list(map(str,args)),values=edit,inputs={str(f):sha(f) for f in [*args[:3],args[-1],cfg,pt.base/'typed_inputs.hpp']})
    if task=='run' and not (p/'settings.json').exists():
        p.mkdir(exist_ok=True)
        env=dict(os.environ,DEEP_CFG=str(cfg),AIR_ROW_SHIFT=edit)
        for key in ('MASK_OWN','DIM_LANE','OWN_INNER','WALK'):env.pop(key,None)
        with (p/'cpu.csv').open('w') as out,(p/'cpu.log').open('w') as err:
            subprocess.run(args,env=env,stdout=out,stderr=err,check=True,timeout=60)
        shutil.copyfile(cfg,p/'input.cfg')
        (p/'settings.json').write_text(json.dumps(data,indent=1))
    assert json.loads((p/'settings.json').read_text())==data
    assert sha(p/'input.cfg')==sha(cfg)
    t=(p/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in t and 'nonfinite_comparisons=0' in t
    if tag=='control':
        ref=obs/(base.name+'-'+label) if probe else src
        assert pt.visits(p)==pt.visits(ref)
        for slot in (290,292,294):assert sha(p/f'ref-{slot}.bin')==sha(ref/f'ref-{slot}.bin')
    return p
if __name__=='__main__':build(sys.argv[1])
