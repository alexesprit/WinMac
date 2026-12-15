"""Retag just the outer, read-only argument table. Run under air/scripts/py."""
from pathlib import Path
import re,hashlib,subprocess,sys,json,struct,shutil,os
from llvmlite import binding as ll
from container_air import pack,unwrap,get
sys.path.append(str(Path(__file__).resolve().parents[2]/"direct/scripts"))
from emit import library
def direct(b,parse_text):
    with ll.create_context() as ctx:
        f=ll.parse_assembly if parse_text else ll.parse_bitcode
        with f(b,context=ctx) as m:
            m.verify()
            return m.as_bitcode() if parse_text else str(m)
def apple(b,parse_text):
    args=[shutil.which('metal-opt'),'-passes=verify','-o','-','-']
    if not parse_text:return subprocess.check_output(args+['-S'],input=b).decode()
    z=subprocess.check_output(args,input=b.encode())
    if z[:4]==bytes.fromhex('dec0170b'):
        i,n=struct.unpack_from('<II',z,8)
        z=z[i:i+n]
    assert z[:4]==b'BC\xc0\xde'
    return z
def replace_end(s,a,b):
    assert s.endswith(a)
    return s[:-len(a)]+b
def adapt(text,slots,old=2,new=1):
    # These kernels have flat signatures, positional air.kernel metadata, and
    # explicit, typed pointer derivations. Never follow a pointer through a load.
    md=list(re.finditer(r'^!\d+ = !\{i32 (\d+), !"air.indirect_buffer", !"air.location_index", i32 (\d+), i32 1, !"air.read", !"air.address_space", i32 (\d+),[^\n]*$',text,re.M))
    selected={int(m[1]):int(m[2]) for m in md if int(m[2]) in slots}
    assert len(selected)==len(slots) and set(selected.values())==set(slots)
    lines={m[0] for m in md if int(m[1]) in selected}
    assert len(lines)==len(selected)
    a=f'addrspace({old})*';b=f'addrspace({new})*'
    md_a=f'!"air.address_space", i32 {old},';md_b=f'!"air.address_space", i32 {new},'
    sig='define void @main('
    kinds={};counts={slot:dict(bitcast=0,getelementptr=0,load=0,phi=0) for slot in slots}
    ptr=re.compile(re.escape(a)+r' (%[-.$\w]+)')
    op=re.compile(r'^  (%[-.$\w]+) = (bitcast|getelementptr|load) ')
    call=kernel=0
    out=[]
    for line in text.split('\n'):
        if line.startswith(sig):
            call+=1
            ps,rest=line[len(sig):].split(') ',1)
            args=ps.split(', ')
            for idx,slot in selected.items():
                tp,val=args[idx].rsplit(' ',1)
                assert val.startswith('%')
                kinds[val]=slot
                args[idx]=replace_end(tp,a,b)+' '+val
            line=sig+', '.join(args)+') '+rest
        elif line.startswith('!') and ')* @main, ' in line:
            kernel+=1
            head,tail=line.split('void (')
            ps,rest=tail.split(')* @main, ')
            args=ps.split(', ')
            for idx in selected:args[idx]=replace_end(args[idx],a,b)
            line=head+'void ('+', '.join(args)+')* @main, '+rest
        elif line in lines:
            assert line.count(md_a)==1
            line=line.replace(md_a,md_b)
        elif line.startswith('  ') and a in line:
            if ' = phi ' in line:
                parts=line.split(' [ ',1)
                inputs=re.findall(r'\[ (%[-.$\w]+), %[-.$\w]+ \]',line)
                if any(k in kinds for k in inputs):
                    assert len(inputs)==line.count('[ ') and all(k in kinds for k in inputs)
                    slot,={kinds[k] for k in inputs}
                    dst=line.split()[0];assert dst not in kinds
                    kinds[dst]=slot
                    counts[slot]['phi']+=1
                    line=replace_end(parts[0],a,b)+' [ '+parts[1]
            use=[m for m in ptr.finditer(line) if m[1] in kinds]
            if use:
                src,=use
                match=op.match(line);assert match,line[:190]
                dst,kind=match.groups()
                slot=kinds[src[1]];counts[slot][kind]+=1
                assert dst not in kinds
                line=line[:src.start()]+b+line[src.start()+len(a):]
                if kind=='bitcast':line=replace_end(line,a,b)
                if kind!='load':kinds[dst]=slot
        out.append(line)
    assert call==kernel==1
    return '\n'.join(out),counts
modes={'base':[],'heap':[0],'root':[2],'both':[0,2]}
def cleaned(t):
    return re.sub(r'; preds = [^\n]*','',t.removeprefix("; ModuleID = '<string>'\n"))
def run(task,arm,path,folder):
    src=Path(path).read_bytes()
    tool={'msc':apple,'direct':direct}[arm]
    bc=unwrap(src)
    t=tool(bc,False)
    root=Path(folder)
    info={}
    for mode,slots in modes.items():
        p=root/(arm+'-'+mode+'.metallib')
        x,stats=adapt(t,slots)
        assert adapt(x,slots,1,2)==(t,stats)
        if task=='run' and not p.exists():
            z=tool(x,True)
            p.write_bytes(pack(src,z) if arm=='msc' else library(z,b'main'))
        zz=unwrap(p.read_bytes())
        if arm=='msc':assert pack(src,zz)==p.read_bytes()
        else:
            for blob in [src,p.read_bytes()]:
                assert library(blob[get(blob,72):],b'main')==blob
        check=tool(zz,False)
        if cleaned(x)!=cleaned(check):
            print([(u[:140],v[:140]) for u,v in zip(cleaned(x).splitlines(),cleaned(check).splitlines()) if u!=v][:3],file=sys.stderr)
            raise AssertionError('assembly changed the IR')
        info[mode]=[stats,int(zz==bc),hashlib.sha256(x.encode()).hexdigest(),hashlib.sha256(zz).hexdigest()]
    print(json.dumps(info))
if __name__=='__main__':run(*sys.argv[1:])
