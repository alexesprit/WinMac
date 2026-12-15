"""Static sampler binding experiment for the retained lighting fixtures only."""
from corpus_roots import *
import json
from statistics import median
slots=root/'air/artifacts/slots';log=root/'air/raw/slots'
for p in slots,log:p.mkdir(exist_ok=True)
replay=root/'replay/artifacts'
lighting={'hair':'A-hair','two':'hair-v2','nohair':'A-nohair'}
sam='%struct._sampler_t addrspace(2)*'
def base_of(t,expect):
    # Require each value consumed through a typed sample/compare/gather argument.
    # This is a witness for the test host ABI, not a contract inferred for other commands.
    assert '!"air.max_samplers", i32 16}' in t
    assert '!"air.sampler"' not in t and t.count('@main')==2
    assert '%struct__desc.3 = type { '+sam+', i64, i64 }' in t
    sig,=re.findall(r'^define void @main\((.*)\) [^\n]*\{$',t,re.M)
    args=sig.split(', ')
    rootarg,=[i for i,x in enumerate(args) if x.startswith('%struct.top_level_global_ab ')]
    assert args[rootarg]==f'%struct.top_level_global_ab addrspace(2)* %{rootarg}'
    assert f'!{{i32 {rootarg}, !"air.indirect_buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2' in t
    line={m[1]:m[2] for m in re.finditer(r'^  ('+var+r') = (.+)$',t,re.M)}
    slots0={}
    for name,x in line.items():
        if not x.startswith('load '+sam+','):continue
        ptr,=re.findall(r'^load %struct\._sampler_t addrspace\(2\)\*, %struct\._sampler_t addrspace\(2\)\* addrspace\(2\)\* ('+var+r'), align 8$',x)
        v,idx=re.fullmatch(r'getelementptr inbounds %struct__desc\.3, %struct__desc\.3 addrspace\(2\)\* ('+var+r'), i64 (\d+), i32 0',line[ptr]).groups()
        base,=re.findall(r'^load %struct__desc\.3 addrspace\(2\)\*, %struct__desc\.3 addrspace\(2\)\* addrspace\(2\)\* ('+var+r'), align 8$',line[v])
        addr,=re.findall(r'^bitcast i8 addrspace\(2\)\* ('+var+r') to %struct__desc\.3 addrspace\(2\)\* addrspace\(2\)\*$',line[base])
        rootptr,=re.findall(r'^getelementptr inbounds i8, i8 addrspace\(2\)\* ('+var+r'), i64 40$',line[addr])
        assert line[rootptr]==f'bitcast %struct.top_level_global_ab addrspace(2)* %{rootarg} to i8 addrspace(2)*'
        assert name not in slots0
        slots0[name]=int(idx)
    assert sorted(slots0.values())==list(range(expect))
    uses=Counter()
    for s in t.splitlines():
        if ' = load '+sam+',' in s:continue
        for v in re.findall(re.escape(sam)+r' ('+var+r')(?=,|\))',s):
            assert v in slots0 and re.search(r'call .*@air\.(?:sample_|gather_)',s),s[:223]
            uses[slots0[v]]+=1
    for name,idx in slots0.items():
        assert len(re.findall(re.escape(name)+r'(?![-.$\w])',t))==uses[idx]+1 and uses[idx]
    return slots0,uses
def direct(t,mapping):
    bindings=sorted(set(mapping.values()))
    assert all(0<=v<16 for v in bindings)
    args,=re.findall(r'^define void @main\((.*)\) [^\n]*\{$',t,re.M)
    before=len(args.split(', '))
    node,=re.findall(r'^!air.kernel = !\{(!\d+)\}$',t,re.M)
    m,=re.findall('^'+node+r' = !\{void \((.+)\)\* @main, !\d+, (!\d+), !\d+\}$',t,re.M)
    types,info=m
    assert len(types.split(', '))==before
    key,=re.findall('^'+info+r' = !\{([!, 0-9]+)\}$',t,re.M)
    assert len(key.split(', '))==before
    start=1+max(map(int,re.findall(r'^!(\d+) =',t,re.M)))
    func=args;sig=types;metadata=key
    for j,n in enumerate(bindings):
        func+=', '+sam+' %study_slot_'+str(n)
        sig+=', '+sam
        metadata+=', !'+str(start+j)
        t+=f'!{start+j} = !{{i32 {before+j}, !"air.sampler", !"air.location_index", i32 {n}, i32 1, !"air.arg_type_name", !"sampler", !"air.arg_name", !"study_slot_{n}"}}\n'
    t=t.replace('define void @main('+args+')','define void @main('+func+')')
    t=t.replace('void ('+types+')* @main','void ('+sig+')* @main')
    t=t.replace(info+' = !{'+key+'}',info+' = !{'+metadata+'}')
    for name,n in mapping.items():
        t=t.replace(sam+' '+name+',',sam+' %study_slot_'+str(n)+',')
    return t
def convert(task,p,original,t,modified,check_uses=True):
    txt=p.with_suffix('.ll');inp=p.with_suffix('.input.ll')
    if task=='run' and not p.exists():
        inp.write_text(modified)
        result=sp.run([lp.metal(),'-passes=function(dce),verify','-o','-','-'],input=modified.encode(),capture_output=True)
        (log/(p.stem+'.verify')).write_bytes(result.stderr)
        if result.returncode:print(result.stderr[-350:])
        result.check_returncode()
        bc=lp.word(result.stdout)
        txt.write_text(lp.typed(bc))
        p.write_bytes(pack(original,bc))
    assert inp.read_text()==modified
    bc=unwrap(p.read_bytes())
    assert pack(original,bc)==p.read_bytes()
    u=txt.read_text()
    if task=='run':assert u==lp.typed(bc)
    if check_uses:assert lp.edges(t)==lp.edges(u)
    assert t.count('store ')==u.count('store ')
    return u
def library(label):return slots/(label+'.metallib')
def prepare(task,programs,group):
    data=[]
    for key in programs:
        q=replay/(lighting[key]+'.metallib')
        if key in ['hair','nohair']:assert sha(q)==sha(local/((hair if key=='hair' else nohair)+'.metallib'))
        b=q.read_bytes()
        original=library(key+'-msc')
        if task=='run' and not original.exists():
            original.with_suffix('.ll').write_text(lp.typed(unwrap(b)))
            original.write_bytes(b)
        assert original.read_bytes()==b
        t=original.with_suffix('.ll').read_text()
        fields,uses=base_of(t,4)
        for mode in ['msc','copy','slots']:
            p=library(key+'-'+mode)
            modified=direct(t,fields) if mode=='slots' else t
            u=t if mode=='msc' else convert(task,p,b,t,modified)
            assert u.count(' = load '+sam+',')==(0 if mode=='slots' else 4)
            assert u.count('!"air.sampler"')==(4 if mode=='slots' else 0)
            assert u.count('%study_slot_')==(4+sum(uses.values()) if mode=='slots' else 0)
            r=[key,mode,sha(q),sha(p),sha(p.with_suffix('.ll')),len(b),p.stat().st_size,
               t.count(' = load '),u.count(' = load '),json.dumps(dict(sorted(uses.items()))),u.count('call void @air.wg.barrier(')]
            data.append(r);print(key,mode,*r[7:],flush=True)
    write(log/(group+'.csv'),'program mode reference lib text old size before after uses barriers',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    prepare(task,lighting,'lighting')
