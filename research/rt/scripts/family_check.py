"""Conservative AIR side of the range-store experiment. A successful proof
still needs the host invariants listed in FAMILY.md. Never run under -O.
"""
from family_screen import *
if not __debug__:raise RuntimeError("assertions required")
ident=r'%[\w.]+'
def args(s):return re.findall(ident,s)
def clean(s):return re.sub(r';.*','',s)
def graph(s):
    fun=s.split('define void @main(',1)[1].split('{\n',1)[1].split('\n}',1)[0]
    assert 'indirectbr' not in fun and 'switch' not in fun and 'invoke' not in fun
    body={};loc={};uses=Counter()
    lab='%head'
    for line in clean(fun).splitlines():
        line=line.strip();
        if not line:continue
        if line.endswith(':'):lab='%'+line[:-1];continue
        body.setdefault(lab,[]).append(line)
        if ' = ' in line:
            key,line=line.split(' = ')
            assert key not in loc
            loc[key]=lab
        uses.update(args(line))
    pred=defaultdict(set);succ={}
    for key,lines in body.items():
        last=lines[-1]
        assert last.startswith('br ') or last=='ret void'
        assert not any(l.startswith(('br ','ret ')) for l in lines[:-1])
        succ[key]=set(re.findall('label ('+ident+')',last))
        for label in succ[key]:
            assert label in body
            pred[label].add(key)
    return body,pred,succ,loc,uses
def match_color(defs,k,size,kind):
    # Follow the complete insert chain backwards, through the vector bitcast.
    fields=[None]*size
    for i in reversed(range(size)):
        assert k in defs
        if i==3 and defs[k].endswith(', i64 2'):continue
        if defs[k].startswith('bitcast <'):
            assert size==4 and i==2 and kind=='float'
            v=one(defs[k],r'^bitcast <4 x i32> ('+ident+r') to <4 x float>$')
            k=v;kind='i32'
        pat=r'^insertelement <'+str(size)+' x '+kind+r'> (.+), '+kind+r' ([^, ]+), i64 '+str(i)+'$'
        k,fields[i]=one(defs[k],pat)
    if k!='undef':
        assert size==4 and not fields[3] and k in [f'<float poison, float poison, float poison, float {j}.000000e+00>' for j in (0,1)]
        fields[3]=k.split()[-1][:-1]
    return fields
def phi(rhs):
    m=re.fullmatch(r'phi i32 \[ (\S+), (\S+) \], \[ (\S+), (\S+) \]',rhs)
    assert m and m[2]!=m[4]
    return {m[2]:m[1],m[4]:m[3]}
def cycle(c,early,flow):
    body,pred,succ,loc,uses=flow
    entry,branch,b,prev,cur,end,xy,rgb,lo,hi,z,cut=original(c,early)
    lines=body[cur]
    assert succ[cur]-{end} and len(succ[cur])==2
    back,=succ[cur]-{end}
    assert pred[cur]=={prev,back} and pred[back]=={cur}
    assert len(body[back])==3
    if early:
        predval=one(branch,r'br i1 ('+ident+')')
        assert body[prev][-2]==predval+' = icmp slt i32 '+lo+', '+hi
    else:
        assert succ[prev]=={cur} and pred[prev]=={c.from1}
        cmp=body[c.from1][-2].split()[0]
        assert body[c.from1][-2:]==[cmp+' = icmp slt i32 '+lo+', 68',f'br i1 {cmp}, label {prev}, label {end}']
    assert all(' = phi ' not in line for line in body[end])
    defs=dict(l.split(' = ') for l in lines+body[back] if ' = ' in l)
    inner=set(defs)
    count=lines[0].split()[0]
    assert lines[1].split()[0]==z
    limit=phi(defs[count]);values=phi(defs[z])
    assert limit[prev]=='0' and values[prev]==lo
    assert defs[limit[back]]==f'add i32 {count}, 1'
    assert defs[values[back]]==f'add i32 {z}, 1'
    done=lines[-2].split()[0];more=body[back][-2].split()[0]
    assert defs[done]==f'icmp eq i32 {values[back]}, {hi}'
    assert lines[-1]==f'br i1 {done}, label {end}, label {back}'
    assert defs[more]==f'icmp ult i32 {limit[back]}, 16384'
    assert body[back][-1]==f'br i1 {more}, label {cur}, label %common.ret'
    assert body['%common.ret']==['ret void']
    # Every loop-local result must die inside the two original blocks.
    localuses=Counter(t for l in lines+body[back] for t in args(l.split(' = ')[-1]))
    assert all(uses[t]==localuses[t] for t in inner)
    assert not inner.intersection([*xy,*c.tex,lo,hi,cut,*[v for _,v in rgb]])
    # No later visit by the lane may change the coordinate or volume handles.
    seen=set();stack=[cur]
    while stack:
        k=stack.pop()
        if k not in seen:seen.add(k);stack.extend(succ[k])
    assert all(loc[t] not in seen for t in (*xy,*c.tex))
    stores=[]
    for line in lines[2:-3]:
        if ' = ' in line:
            assert line.split(' = ')[1].startswith(('insertelement ','bitcast ','icmp sgt ','select '))
        else:
            expr=r'^call void @air\.write_texture_3d\.v4f32\(%struct\._texture_3d_t addrspace\(1\)\* ('+ident+r'), <3 x i32> ('+ident+r'), <4 x float> ('+ident+r'), i32 0, i32 3\)$'
            stores.append(one(line,expr))
    assert len(stores)==2
    for j,(tex,pos,color) in enumerate(stores):
        assert tex==c.tex[j] and uses[tex]==2
        assert match_color(defs,pos,3,'i32')==[*xy,z]
        vals=match_color(defs,color,4,'float')
        assert vals[:3]==[v for ty,v in rgb[3*j:3*j+3]]
        alpha=vals[3]
        if early or not j:
            assert alpha==str(j)+'.000000e+00'
        else:
            sel=one(defs[alpha],r'^bitcast i32 ('+ident+') to float$')
            cmp=one(defs[sel],r'^select i1 ('+ident+'), i32 0, i32 1065353216$')
            assert defs[cmp]==f'icmp sgt i32 {z}, {cut}'
    assert lines[-3]==values[back]+' = '+defs[values[back]]
def proof(s):
    # Reject secondary entry points, unordered memory and unknown side effects.
    assert s.count('\ndefine ')==1 and s.count('call void @air.write_texture_3d')==4
    assert not re.search(r'\b(atomic\w*|cmpxchg|volatile|fence|store|alloca)\b|addrspace\(3\)',clean(s))
    known=set('clz convert ctz fast_exp2 fast_fabs fast_floor fast_fmax fast_fmin fast_fract fast_log2 fast_rint fast_rsqrt fast_saturate fast_sqrt fence_texture_2d fma gather_texture_2d read_texture_2d read_texture_2d_array read_texture_3d read_texture_buffer_1d sample_compare_depth_2d sample_texture_2d sample_texture_2d_array sample_texture_3d simd_broadcast_first simd_or write_texture_2d write_texture_3d'.split())
    for call in re.findall(r'\bcall [^\n]+',s):
        sym=one(call,r'@([\w.]+)\(')
        assert sym=='llvm.umin.i32' or (sym.startswith('air.') and sym.split('.')[1] in known)
    c=Column(s);flow=graph(s)
    for early in (True,False):cycle(c,early,flow)
    return c

def edits(s,c):
    # Semantic changes to one operation at a time. No edits are dispatched.
    def edit(label,where,old,new):
        assert old in where and where in s
        result=s.replace(where,where.replace(old,new,1),1)
        assert result!=s
        return label,result
    e,branch,b,prev,cur,end,(x,y),rgb,lo,hi,z,cut=original(c,True)
    yield edit('mask',b,'i32 0, i32 3)','i32 1, i32 3)')
    yield edit('texture',b,c.tex[1],c.tex[0])
    yield edit('early z',b,'i32 '+z+', i64 2','i32 '+x+', i64 2')
    yield edit('early hi',b,'i32 '+one(b,r'^  ('+ident+r') = add i32 '+z+', 1')+', '+hi,'i32 '+z+', '+hi)
    yield edit('early start',b,'[ '+lo+', '+prev,'[ '+hi+', '+prev)
    yield edit('early increment',b,'add i32 '+z+', 1','add i32 '+z+', 2')
    yield edit('early alpha',b,'float 0.000000e+00>','float 1.000000e+00>')
    yield edit('early channel',b,'float '+rgb[0][1]+', i64 0','float '+rgb[0][1]+', i64 2')
    yield edit('early guard',e,'icmp slt','icmp sle')
    yield edit('early branch',b,'label '+end,'label %common.ret')
    cp=one(b,r'^  ('+ident+r') = phi i32 .*?\[ 0, '+prev+r' \]')
    yield edit('initial budget',b,'[ 0, '+prev,'[ 3, '+prev)
    yield edit('budget step',s,'add i32 '+cp+', 1\n','add i32 '+cp+', 2\n')
    yield edit('late cmp',c.loop,'icmp sgt','icmp sge')
    yield edit('late branch',c.loop,'label '+c.stop,'label %common.ret')
    yield edit('late alpha',c.loop,'i32 0, i32 1065353216','i32 1065353216, i32 0')
    yield edit('late sign',c.loop,'icmp sgt','icmp ugt')
    yield edit('late guard',c.end,'icmp slt i32 '+c.initial+', 68','icmp sle i32 '+c.initial+', 68')
    yield edit('late coordinate',c.loop,'i32 '+x+', i64 0','i32 '+y+', i64 0')
    yield edit('late increment',c.loop,'add i32 '+c.z+', 1','add i32 '+c.z+', 2')
    yield edit('escape',s,'  ret void','  %esc = add i32 '+z+', 2\n  ret void')
    yield edit('alias',s,'  ret void','  %esc = bitcast %struct._texture_3d_t addrspace(1)* '+c.tex[0]+' to i8 addrspace(1)*\n  ret void')
    yield edit('new effect',s,'  ret void','  call void @air.fence_texture_3d()\n  ret void')
    call=next(l for l in b.splitlines() if l.startswith('  call void'))
    yield edit('more stores',b,call,call+'\n'+call)
def verify(mode):
    report=[]
    for h in family:
        for route in ('msc','direct'):
            s=raw(h,route)
            c=proof(s)
            # Alpha-renamed XY and volume handles leave decisions unchanged.
            renamed=swap(s,dict(zip([*c.tex,*list(c.args)[1:3]],['%A.tex','%B.tex','%Xpos','%Ypos'])))
            assert proof(renamed).tex==['%A.tex','%B.tex']
            for label,changed in edits(s,c):
                try:proof(changed)
                except (AssertionError,ValueError,KeyError,IndexError) as exc:
                    report.append([h,route,label,exc.__class__.__name__])
                else:raise AssertionError((h,route,label))
            print(h[:4],route,'accepted and renamed',len(report),'rejections',flush=True)
    store_table(fr/'mutants.csv','hash route mutation rejection',report,mode)
if __name__=='__main__':verify(sys.argv[1])
