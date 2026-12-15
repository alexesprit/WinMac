"""Record evidence of typed reads in original full control flow.
Diagnostic only. The fourth typed component is unused in all three graphs.
"""
from family_device import *
extra=[h for h in family if model.layout(h)[1]]
diag=fa/'typed';logdir=fr/'typed'
for p in diag,logdir:p.mkdir(exist_ok=True)
def verify_extra(h):
    p=Program(h);b=p.handles();seen=[]
    for k,v in p.d.items():
        if v[1]=='call' and v[2].startswith('dx.op.bufferLoad.') and b[v[4]][1]==21:
            users=[q for q in p.d.values() if k in q]
            assert all(t[1]=='extract' for t in users)
            assert sorted(int(t[-1]) for t in users)==[0,1,2]
            seen.append(k)
    assert len(seen)==4
def insertions(s,route):
    lines=[q for q in s.splitlines() if ' call ' in q and '@air.read_texture_buffer_1d.' in q]
    assert len(lines)==6
    group,lane=('%2','%0') if route=='msc' else ('%group','%simd')
    assert f'<3 x i32> {group}' in s and f'i32 {lane}' in s
    assert ('i32 '+('0' if route=='msc' else '4')+', !"air.thread_index_in_simdgroup"') in s
    assert 'i32 2, !"air.threadgroup_position_in_grid"' in s
    initial=f'''  %probe.group = extractelement <3 x i32> {group}, i64 0
  %probe.first = mul i32 %probe.group, 32
  %probe.index = add i32 %probe.first, {lane}
  %probe.out = getelementptr <4 x i32>, <4 x i32> addrspace(1)* %ranges, i32 %probe.index
'''
    at=s.index('\n',s.index('define void @main('))+1 if route=='msc' else s.index('b0:\n')+4
    s=s[:at]+initial+s[at:]
    for j,line in enumerate(lines[2:]):
        reg=line.split()[0];integer='s.v4i32' in line
        assert integer==bool(j%2)
        ty='i32' if integer else 'float'
        idx=one(line,r', i32 (%[\w.]+), i32 0\)$')
        code=f'''
  %D.old = load <4 x i32>, <4 x i32> addrspace(1)* %probe.out, align 16
  %D.data = extractvalue {{ <4 x {ty}>, i8 }} {reg}, 0
  %D.word = extractelement <4 x {ty}> %D.data, i64 3'''
        val='%D.word'
        if not integer:
            code+='\n  %D.bits = bitcast float %D.word to i32'
            val='%D.bits'
        code+=f'''
  %D.x = insertelement <4 x i32> <i32 {int(not integer)}, i32 {int(integer)}, i32 0, i32 0>, i32 {idx}, i64 2
  %D.v = insertelement <4 x i32> %D.x, i32 {val}, i64 3
  %D.next = add <4 x i32> %D.old, %D.v
  store <4 x i32> %D.next, <4 x i32> addrspace(1)* %probe.out, align 16'''
        s=model.replace(s,line,line+code.replace('%D.',f'%read{j}.'))
    return formal(s,3)
def library(h,kind,mode='audit'):
    route=kind.split('-')[0]
    verify_extra(h)
    return compile_air(h,route,insertions(raw(h,route),route),h+'-'+route+'-diagnostic',mode)
def payload():
    return model.replace(model.wide(),'extra.resize(4096);',r'''extra.resize(4096);
                for(U j=0;j<extra.size();j++)extra[j][3]=0x13570000u+(j+1)*0x1001u;''')
def replay():
    text=driver().replace('model/wide.hpp','typed/stamped.hpp')
    lo=text.index('    NSMutableArray<id<MTLComputePipelineState>> *writers')
    hi=text.index('    constexpr U nbytes=',lo)
    text=text[:lo]+text[hi:]
    text=model.replace(text,'nbytes=772096','nbytes=32*1024*16')
    lo=text.index('        if(split){\n            auto pd=')
    hi=text.index('        auto t0=',lo)
    text=text[:lo]+text[hi:]
    text=text.replace('split?4:2','2').replace('split?v[2].timestamp:0','0ull').replace('split?v[3].timestamp:0','0ull')
    assert 'writer' not in text and 'v[2].timestamp' not in text
    return text
def interpreter():
    s=model.checked().replace('wide.hpp','stamped.hpp')
    s=model.replace(s,'static W regs','static V trace[1024*32];\nstatic W regs')
    s=model.replace(s,'v=in.extra.at(a);break;',r'''v=in.extra.at(a);
                V &row=trace[32*grp+lane];row[d[1]]++;row[2]+=a;row[3]+=v[3];break;''')
    s=model.replace(s,'    if(bad)return 2;',r'''    if(bad)return 2;
    FILE *fp=fopen(argv[5],"wb");assert(fp);
    assert(fwrite(trace,sizeof(trace),1,fp)==1);fclose(fp);return 0;''')
    return s
def build():
    (diag/'stamped.hpp').write_text(payload())
    src=diag/'cpu.cpp';src.write_text(interpreter())
    sp.run(['xcrun','clang++','-ffp-contract=off','-std=c++17','-O3','-I',model.fm,src,'-o',diag/'cpu'],check=True)
    compile_host('typed_probe',replay())
    for h in extra:
        for route in ['msc','direct']:print(library(h,route,'build').name,flush=True)
def case(h,mask,mode):
    verify_extra(h)
    priv=family.index(h)%2
    tag=f'probe-{h[:4]}-{mask}'
    old=f'grid-{h[:4]}-short-{mask}-{priv}'
    table,env=authorize(h,'short',mask)
    key='wide-'+model.casekey(h,'short',mask,1024)
    p=model.rm/key;meta=json.loads((p/'meta.json').read_text())
    dst=diag/(tag+'.bin');log=logdir/(tag+'.txt');ev=logdir/(tag+'.csv')
    cmd=meta['cmd'];cmd[0]=str(diag/'cpu');cmd[5]=str(dst)
    if mode=='cpu' and not dst.exists():
        with log.open('w') as e,ev.open('w') as f:sp.run(cmd,stdout=f,stderr=e,env=dict(os.environ,**meta['env']),timeout=120,check=True)
    assert sha(ev)==sha(p/'events.csv') and log.read_text()==(p/'cpu.log').read_text()
    expected=dst.read_bytes()
    assert len(expected)==524288
    values=list(struct.iter_unpack('<4I',expected))
    counts=[sum(q) for q in zip(*values)]
    assert counts[0]==0 and counts[1]==150436*mask
    active=sum(bool(q[1]) for q in values)
    if mode=='cpu':
        print(tag,active,counts);return
    kinds=['msc-trace','direct-trace']
    if mode=='run' and not (fr/tag).exists():
        invoke(tag,h,'short',kinds,fa/f'typed_probe{priv}',model.fm/(h+'.slots'),1024,1,1,priv,stagefn=library,env_add=env)
    dest,rec,info,*_=provenance(tag)
    assert info['kinds']==kinds and all(info['env'][k]==v for k,v in env.items())
    idx=json.loads((fr/old/'meta.json').read_text())['kinds'].index('msc')
    result=[]
    for i,k in enumerate(kinds):
        assert sha(dest/(k+'.metallib'))==sha(library(h,k))
        same=sum(sha(dest/f'gpu-{i}-{q}.bin')==sha(fa/old/f'gpu-{idx}-{q}.bin') for q in range(281,291))
        actual=(dest/(k+'.records')).read_bytes()
        assert len(actual)==len(expected)
        seen=list(struct.iter_unpack('<4I',actual))
        delta=sum(q!=w for q,w in zip(values,seen))
        print(tag,k,'surfaces',same,'lanes',active,'totals',list(map(sum,zip(*seen))),'deltas',delta,flush=True)
        result.append([tag,k,same,active,*counts,delta,sha(dst),sha(dest/(k+'.records'))])
    store_table(rec/'verification.csv','tag route equal active float uint sum_index sum_stamp lane_diffs cpu gpu',result,mode)
    assert all(q[2]==10 and q[8]==0 for q in result)
    return result
def batch(mode):
    assert (diag/'stamped.hpp').read_text()==payload() and (diag/'cpu.cpp').read_text()==interpreter()
    assert (fa/'typed_probe.mm').read_text()==replay()
    result=[]
    for h in extra:
        for mask in [0,1]:result+=case(h,mask,mode) or []
    if mode!='cpu':store_table(logdir/'verification.csv','tag route equal active float uint sum_index sum_stamp lane_diffs cpu gpu',result,mode)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:batch(arg)
