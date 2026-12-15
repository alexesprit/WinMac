"""Disentangle the repeated fallback from early-exit branch and selector costs."""
from rows_build import *
from rows_run import sr,host,mixed
from rows_check import group
def split(info):
    text,g,kills,cols,channels,ptr,_=info
    prefix,rest=text.split('\nslice53837:')
    branch='  br i1 %slice53836, label %slice53837, label %slice53749'
    assert prefix.count(branch)==1
    prefix=prefix.replace(branch,'''  br i1 %slice53836, label %slice53837, label %gate

gate:
  %doneprefix = icmp eq i32 %slice53798, 8
  br i1 %doneprefix, label %tail, label %slice53749

tail:
  %tcount = phi i32 [ %slice53834, %gate ], [ %tslice53834, %tail ]
  %tindex = phi i32 [ %slice53798, %gate ], [ %tslice53798, %tail ]
  %tacc = phi i32 [ %slice53831, %gate ], [ %tslice53831, %tail ]''')
    assert prefix.count(', %slice53749 ]')==3
    prefix=prefix.replace(', %slice53749 ]',', %gate ]')
    alias={k:v[0] for k,v in cols.items()}
    ops=body(g,kills)
    alias.update({v:'%t'+v[1:] for v in ops if v.startswith('%')})
    alias.update({header:'%tail','%slice53750':'%tcount',index:'%tindex','%slice53752':'%tacc'})
    prefix+=''.join(emit(g,v,alias) for v in ops)
    needle='[ %slice53831, %slice53749 ]'
    assert rest.count(needle)==1
    return prefix+'\nslice53837:'+rest.replace(needle,needle+', [ %tslice53831, %tail ]')
def prefix_select(info,exits=()):
    # All source loads of coefficients dominate entry. The count slot is
    # immutable in this fixture. Do no speculative memory access beyond it.
    text=peel(info)
    for n in range(1,7):
        if n in exits:continue
        cond=f'%p{n}slice53836'
        label=f'%peel{n+1}'
        def swap(a,b):
            nonlocal text
            assert text.count(a)==1,a
            text=text.replace(a,b)
        swap(f'br i1 {cond}, label %slice53837, label {label}',f'br label {label}')
        swap(f'[ %p{n}slice53831, %peel{n} ], ','')
        src=f'%p{n+1}slice53831'
        start=text.index('  '+src+' = ')
        stop=text.index('\n',start)
        temp=src+'.tmp'
        val=text[start:stop].replace(src,temp)
        text=text[:start]+val+f'\n  {src} = select i1 {cond}, i32 %p{n}slice53831, i32 {temp}'+text[stop:]
    return text
def factor(info):
    # Hoist only pure data flow feeding the multiplier. Recreate all eight
    # factors in a separate block reached only on the old loop-entry edge.
    text,g,kills,cols,_,_,_=info
    prefix,body_text=text.split('\nslice53749:')
    old,rest=body_text.split('\nslice53837:')
    factor='%slice53821'
    inside=body(g,kills)
    needed={factor}
    for v in reversed(inside):
        if v in needed:
            assert g.s[v].split()[0] in ('fneg','fmul','fadd','call','bitcast','and','icmp','or','select')
            if 'call' in g.s[v]:assert any('@air.'+f+'(' in g.s[v] for f in ['fma.f32','fast_saturate.f32'])
            needed.update(x for x in names.findall(g.s[v]) if x in inside)
    assert all(g.users[v]<=needed for v in needed-{factor})
    assert set(cols)=={x for v in needed for x in names.findall(g.s[v]) if x in cols}
    assert not any(x in [index,'%slice53750','%slice53752'] for v in needed for x in names.findall(g.s[v]))
    assert prefix.count(header)==1
    out=prefix.replace(header,'%factors')+'\nfactors:\n'
    result=[]
    for n in range(8):
        alias={k:c[n] for k,c in cols.items()}
        alias.update({v:f'%f{n}'+v[1:] for v in needed})
        out+=''.join(emit(g,v,alias) for v in inside if v in needed)
        result.append(alias[factor])
    out+='  br label '+header+'\n\nslice53749:'+old[:old.index('  %slice53753 =')].replace('%slice53689','%factors')
    prev=result[0]
    for n in range(1,8):
        out+=f'''  %ix{n}.match = icmp eq i32 {index}, {n}
  %f{n}.multiplier = select i1 %ix{n}.match, float {result[n]}, float {prev}
'''
        prev=f'%f{n}.multiplier'
    out+=''.join(emit(g,v,{factor:prev}) for v in inside if v not in needed)
    return out+'\nslice53837:'+rest
kinds=['','peel','split','pred','factor']
def build_tail(mode):
    for k,info in model('audit').items():
        for variant,func in [('split',split),('pred',prefix_select),('factor',factor)]:
            key=name(k,variant)
            data,text=optimize((dest/(k+'.metallib')).read_bytes(),'dce,verify',func(info))
            lib=dest/(key+'.metallib');ir=dest/(key+'.ll')
            if mode=='run':
                lib.write_bytes(data);ir.write_text(text)
            else:assert data==lib.read_bytes() and text==ir.read_text()
            print(key,len(data),text.count(' = select '),text.count(' = load '))
def table_text(pattern):
    choices={'r9':'hash32(j)%9','r64':'hash32(j)%64','all8':'8u','single':'2u',
             'edge':'((unsigned[]){0,1,2,3,4,5,6,7,8,9,10,13,127,254,255,0})[(j/4+j)%16]'}
    return mixed+'''
    for(unsigned j=0;j<248;j++) {
        uint32_t *field=(uint32_t*)t.contents+j*128+15;
        *field=(*field&0xffffffu) | (('''+choices[pattern]+''')<<24);
    }
'''
def task(mode,pattern):
    probe=pattern=='edge'
    label='tail-'+pattern
    files=[label+'-'+k for k in (['probe'] if probe else ['fwd','rev'])]
    programs=[name(k,v) for k in ['union','lane'] for v in kinds]
    if mode=='gpu':
        for f in files:
            print(f,flush=True)
            sr.run(f,f.endswith('-rev'),512 if probe else 4096,1 if probe else 12,
                   table_text(pattern),modes=programs)
            host(log/f)
    group('run' if mode=='gpu' else mode,label,files,1 if probe else 12)
if __name__=='__main__':
    if sys.argv[1]=='build':build_tail(sys.argv[2])
    else:
        for pattern in sys.argv[2:]:task(sys.argv[1],pattern)
