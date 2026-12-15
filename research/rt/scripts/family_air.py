"""Use a new device pointer argument, with no synthetic descriptor heap slot."""
from family_check import *
from container_air import pack
def formal(s,index):
    # Preserve the original eight/nine MSC parameters or seven direct ones.
    assert '%ranges)' not in s and 0<=index<31
    assert set(map(int,re.findall(r'!"air.location_index", i32 (\d+)',s)))=={0,1,2}
    assert index not in {0,1,2}
    ty='<4 x i32> addrspace(1)*'
    k=one(s,r'^!air.kernel = !\{(!\d+)\}$')
    orig=one(s,'^'+k+r' = !\{void \(.*\)\* @main, !\d+, !\d+, !\d+\}$')
    a=one(orig,r'@main, !\d+, (!\d+), !\d+')
    items=one(s,'^'+a+r' = !\{(?:!\d+, )*!\d+\}$')
    n=items.count(',')+1
    header=one(s,r'^define void @main\(.*\)(?: local_unnamed_addr)? \{$')
    assert n==header.count(',')+1
    new=one(header,r'^(define void @main\(.*)\)(?: local_unnamed_addr)? \{$')
    before=orig.split(')* @main')[0]
    assert before.count(',')+1==n
    number=max(map(int,re.findall(r'^!(\d+) = ',s,re.M)))+1
    tag=f'!{number}'
    s=s.replace(orig,orig.replace(before,before+', '+ty))
    s=s.replace(items,items[:-1]+', '+tag+'}')
    s=s.replace(header,header.replace(new,new+', '+ty+' %ranges'))
    return s.rstrip()+'\n'+tag+' = !{i32 '+str(n)+', !"air.buffer", !"air.location_index", i32 '+str(index)+', i32 1, !"air.read_write", !"air.address_space", i32 1, !"air.arg_type_size", i32 16, !"air.arg_type_align_size", i32 16, !"air.arg_type_name", !"uint4", !"air.arg_name", !"ranges"}\n'
def separate(s,route,index=3):
    c=proof(s)
    s=rewrite(c,route,6)
    # Drop *all* pointer arithmetic and heap loads from the old experiment.
    for prefix in ['after','before']:
        i=s.index(f'  %{prefix}.raw = bitcast')
        j=s.index(f'  %{prefix}.y = mul',i)
        assert len(s[i:j].splitlines())==4
        s=swap(s[:i]+s[j:],{'%'+prefix+'.base':'%ranges'})
    assert 'i64 7656\n' not in s
    return formal(s,index)
def promote(h,route,s,mode):
    src=local(s,route)
    src=re.sub(r'^target (?:triple|datalayout) = .*\n','',src,flags=re.M)
    p=fa/f'{h}-{route}-phi.ll'
    if mode=='build' and not p.exists():
        z=sp.run([tool,'-S','-passes=mem2reg','-','-o','-'],input=src,text=True,capture_output=True)
        (fr/(p.stem+'.log')).write_text(z.stderr)
        z.check_returncode();p.write_text(z.stdout)
    return splice(s,parse(p.read_text()))
def compile_air(h,route,s,stem,mode):
    dest=fa/(stem+'.metallib')
    if mode=='build' and not dest.exists():
        orig=lib(h,route).read_bytes()
        dest.with_suffix('.ll').write_text(s)
        if route=='direct':
            bits=sp.check_output(['metal-as','-','-o','-'],input=s.encode())
            if bits[:4]==bytes.fromhex('dec0170b'):bits=bits[20:20+struct.unpack_from('<I',bits,12)[0]]
            data=pack(orig,bits)
        else:data=optimize(orig,'verify',s)[0]
        dest.write_bytes(data)
        dest.with_suffix('.sha').write_text(sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n')
    assert s==dest.with_suffix('.ll').read_text()
    assert dest.with_suffix('.sha').read_text()==sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n'
    return dest
def library(h,route,mode):
    s=separate(raw(h,route),route)
    text=promote(h,route,s,mode)
    return compile_air(h,route,text,h+'-'+route+'-slot',mode)
if __name__=='__main__':
    mode=sys.argv[1];results=[]
    for h in family:
        for route in ('msc','direct'):
            p=library(h,route,mode)
            results.append([h,route,p.stat().st_size,sha(p),sha(p.with_suffix('.ll'))])
            print(h[:4],route,p.stat().st_size,flush=True)
    store_table(fr/'libraries.csv','hash route bytes sha ll',results,mode)
