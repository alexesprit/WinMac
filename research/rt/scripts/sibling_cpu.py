"""Generalize the local synthetic path checks over admitted host bytecode."""
from sibling_scan import *
import re
def available():
    return {r['hash']:r for s in ['initial','other','more'] for r in records(logs/(s+'.csv')) if r['status']=='ok'}
def targets():
    return [h for h,v in available().items() if v['lost'] in ('','50 11 66 11')]
def spec(h):
    z,d=info[h]
    assert len(z)<=2 and len(d)==2 and d[0]['selector']==d[1]['selector']
    val=lambda s:int(s[1:])
    q=[layout(h),val(d[0]['first']),val(d[1]['first']),val(d[0]['selector']),len(z)]
    for e in z:
        q.extend([val(e[k]) for k in ['duplicate','union','broadcast','guard']])
    return ' '.join(map(str,q))+'\n'
def build():
    shutil.copyfile(b/'typed_inputs.hpp',home/'typed_inputs.hpp')
    shutil.copyfile(b/'ops.h',home/'ops.h')
    s=(b/'walk.cpp').read_text()
    s=subst(s,'blockCount==1373','blockCount>0 && blockCount<2048')
    s=subst(s,'blocks=%u/1373','blocks=%u/%u')
    s=subst(s,'grp,invocations,visited,most','grp,invocations,visited,blockCount,most')
    s=subst(s,'static U trace[32][17];',r'''static U trace[32][17];
static U nstat,wid,mip,index_site,nmask,masks[2][4];
static void parse(const char *path){
    FILE *f=fopen(path,"r");assert(f);
    assert(fscanf(f,"%u%u%u%u%u",&nstat,&wid,&mip,&index_site,&nmask)==5);
    assert(nstat<=8 && nmask<=2 && wid!=mip);
    for(U i=0;i<nmask;i++)for(auto &a:masks[i])assert(fscanf(f,"%u",&a)==1 && a<100000);
    fclose(f);
}
static bool is(U k, U j){
    for(U i=0;i<nmask;i++)if(masks[i][j]==k)return true;
    return false;
}''')
    s=subst(s,'assert(argc>=6);','assert(argc==8);parse(argv[7]);')
    s=subst(s,'k==88230 || k==88269','k==wid || k==mip')
    s=subst(s,'k==88230?4:7','k==wid?4:7')
    s=subst(s,'if(bylane){','if(bylane && k==wid){')
    s=subst(s,'own && k==78440','own && is(k,2)')
    s=subst(s,'k==78399 || k==78401','is(k,0) || is(k,1)')
    s=subst(s,'            auto &range=descriptors',r'''            U ty=d[1];
            bool ok=(ty==11||ty==12)?in.buf.count(slot):
                (ty==10||ty==4106)?in.views.count(slot):
                in.tex.count(slot)&&in.tex.at(slot).kind==ty;
            if(!ok){issue("handle-type",slot,ty,d[2]);exit(8);}
            if(slot>=320 && ty!=1){issue("descriptor",slot,ty);exit(8);}
            auto &range=descriptors''')
    s=subst(s,'                if(ins.op==OP_tex)',r'''                if(ins.op==OP_tex && slot>=320){
                    U &c=trace[lane][0];
                    if(c>=3 || wordAt(1)!=im.w-256 || slot!=trace[lane][3]){
                        issue("late read",slot,wordAt(1),c);exit(8);
                    }
                    trace[lane][10+c++]=wordAt(1);
                }
                if(ins.op==OP_tex)''')
    s=subst(s,'            if(d[6]>=(d[7]?128:6))',r'''            if(slot>=320 || ((ins.op==OP_compare)!=(slot==109)) ||
                (ins.op==OP_compare && (d[7] || d[6]!=1)))issue("sampling form",slot,d[6],d[7]);
            if(d[6]>=(d[7]?128:nstat))''')
    i=s.index('    if(k==1652');j=s.index('\n}\n// Structured paths',i)
    s=s[:i]+r'''    if(k==index_site)trace[lane][3]=U(out)>>5;
    if(ins.op==OP_dim && slot>=320){
        ++trace[lane][1];trace[lane][2]=slot;
        trace[lane][13]=v[0];trace[lane][14]=v[3];
    }
    for(U t=0;t<nmask;t++)if(k==masks[t][3]){
        probes[grp][lane]++;
        if(out){
            U pos=regs[masks[t][2]+1][lane];
            U &prior=taken[grp][lane];
            if(pos>=32 || (1u<<pos)<=prior){issue("unexpected traversal",pos,t,prior);exit(8);}
            prior|=1u<<pos;
        }
        selected[grp][lane]|=1u<<t;
    }'''+s[j:]
    (home/'walk.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,home/'walk.cpp','-o',home/'walk'],check=True)
rules=dict(rules,common=[7]*8)
def scenario(key):
    if key.startswith('dual-'):return scenario('next-'+key[5:])
    if key in choices:return fixture(key)
    if key.startswith('early-'):
        cfg,*more=scenario(key[6:])
        return cfg+[buf(52,84,2.)],*more
    if key.startswith('next-'):
        cfg,*more=scenario(key[5:])
        assert cfg[0]==(0,97,1,179,1)
        return [(0,97,2,179,1)]+cfg[1:],*more
    if key in ('shared32','clear32','bright32'):
        cfg,indices,limit,mask,width,levels=fixture('u32')
        if key=='bright32':
            cfg=cfg+[buf(73,i*512+88,8.) for i in range(24)]
        else:
            mask='common' if key=='shared32' else 'allzero'
            old=typed_mix.parts('triple')
            assert cfg[:len(old)]==old
            cfg=typed_mix.items7(typed_mix.positions,dict(zip(typed_mix.ids,rules[mask])),24)+cfg[len(old):]
        return cfg,indices,limit,mask,width,levels
    raise KeyError(key)
def folder(h,key,n,method):
    return logs/f'{h[:4]}-{key}-{n}-{method}'
def simulate(h,key,n,method):
    d=folder(h,key,n,method)
    assert len([v for v in info if v.startswith(h[:4])])==1
    v=available()[h]
    for ext,field in [('.slots','slots'),('.ops','bytecode')]:assert sha(home/(h+ext))==v[field]
    assert h in targets()
    cfg=scenario(key)[0]
    if not (d/'cpu.json').exists():
        d.mkdir(exist_ok=True)
        p=d/'input.cfg';p.write_text(''.join(' '.join(map(str,z))+'\n' for z in cfg))
        ctrl=d/'control';ctrl.write_text(spec(h))
        args=[home/('walk8' if key.startswith('dual-') else 'walk'),home/(h+'.ops'),home/(h+'.slots'),'7',str(n),d,'0',ctrl]
        env=dict(os.environ,DEEP_CFG=str(p),WALK='1')
        for opt,val in zip(('MASK_OWN','DIM_LANE'),modes[method]):
            if val:env[opt]='1'
            else:env.pop(opt,None)
        with (d/'cpu.csv').open('w') as log,(d/'cpu.log').open('w') as err:
            code=sp.run(args,env=env,stdout=log,stderr=err,timeout=90).returncode
        meta=dict(inputs={str(x):sha(x) for x in [*args[:3],ctrl,p,home/'typed_inputs.hpp']},h=h,mode=method,key=key,n=n,status=code)
        (d/'cpu.json').write_text(json.dumps(meta,indent=1))
    return check(h,key,n,method)
def check(h,key,n,method):
    d=folder(h,key,n,method)
    meta=json.loads((d/'cpu.json').read_text())
    assert [meta[x] for x in ['h','key','n','mode']]==[h,key,n,method]
    assert (d/'control').read_text()==spec(h) and all(sha(Path(x))==v for x,v in meta['inputs'].items())
    assert [tuple(map(int,v.split())) for v in (d/'input.cfg').read_text().splitlines()]==scenario(key)[0]
    return meta['status']
def pilot(hashes,key='u32'):
    for h in hashes:
        code=simulate(h,key,1,'stock')
        d=folder(h,key,1,'stock')
        msgs=[x for x in (d/'cpu.log').read_text().splitlines() if x.startswith(('group','nonfinite_','libc++','Assertion'))]
        if code and not msgs:msgs=(d/'cpu.log').read_text().splitlines()[-2:]
        print(h,code,' '.join(msgs)[:146],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='build':build()
        if k=='pilot':pilot([h for h in select() if h in targets()])
        if k=='all':pilot(targets())
        if k=='next':pilot([h for h in targets() if check(h,'u32',1,'stock')], 'next-u32')
