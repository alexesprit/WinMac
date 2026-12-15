"""Differential typed AIR edits on either side of the experimental writer."""
import math
if not hasattr(math, "exp2"):math.exp2=lambda x: 2.0**x  # Unused AGX elementary test imported on Python 3.9.
from writer_suite import *
from container_air import pack, struct
from collections import Counter
import llvmlite.binding as llvm
study = base/'attributes'
logs = base.parent/'raw/attributes'
for d in (study,logs):d.mkdir(exist_ok=True)
threads = {v['key']:v['threadgroup'].split()[1:4] for v in json.loads((raw/'from-ssa.json').read_text())}
keys = dict(resolve='9a6eb0b35e956927',gather='776d835da5ffa646',sibling='230256e20bfd61ab')
def jobs():
    for name,geom in threads.items():
        left=out/'from-ssa'/(name+'-old.metallib')
        right=(out/('source-'+name+'-explicit2')/'output.metallib' if name in ('mat','hair') else
               out/'from-ssa'/(name+'.metallib'))
        yield name,geom,left,right
    for name,h in keys.items():
        yield name+'-msc',threads[name],u.lib(h,'msc'),dest(h,'msc','abi')/'output.metallib'
def read(p):
    with llvm.create_context() as ctx,llvm.parse_bitcode(unwrap(p.read_bytes()),context=ctx) as m:
        m.verify()
        return str(m)
def assemble(s):
    with llvm.create_context() as ctx,llvm.parse_assembly(s,context=ctx) as m:
        m.verify()
        b=m.as_bitcode()
    if b[:4]==bytes.fromhex('dec0170b'):
        start,n=struct.unpack_from('<II',b,8)
        b=b[start:start+n]
    assert b[:4]==b'BC\xc0\xde'
    return b
decl=re.compile(r'^(declare (?:[^@\n]+)@([^(\n]+)\(.*\)(?: local_unnamed_addr)?)(?: #(\d+))?$',re.M)
def attrs(s):
    groups=dict(re.findall(r'^attributes #(\d+) = \{ (.*) \}$',s,re.M))
    rows=decl.findall(s)
    assert len(rows)==s.count('\ndeclare ')
    table={fn:groups[i] if i else '' for _,fn,i in rows}
    assert len(table)==len(rows)
    return table
def calls(s):return Counter(re.findall(r'call [^@\n]*@([^(\n]+)\(',s))
def inspect(task):
    data=[];symbols=[]
    pats='volatile atomic inbounds nsw nuw exact fast nnan ninf nsz arcp contract afn reassoc icmp select br phi load store getelementptr bitcast'.split()
    for key,geom,l,r in jobs():
        a,b=read(l),read(r)
        assert calls(a)==calls(b)
        for side,s,p in [('src',a,l),('fork',b,r)]:
            table=attrs(s)
            for symbol,f in table.items():symbols.append([key,side,symbol,f,calls(s)[symbol]])
            tokens=Counter(re.findall(r'\b\w+\b',s))
            data.append([key,side,sha(p),sha_bytes(unwrap(p.read_bytes())),len(table),sum(map(bool,table.values())),
                         s.count('!alias.scope '),s.count('!noalias '),s.count('!tbaa '),s.count('!invariant.load '),
                         *[tokens[w] for w in pats]])
            view=study/(key+'-'+side+'.ll')
            if task=='run':view.write_text(s)
            assert view.read_text()==s
        print(key,'calls',sum(calls(a).values()),'decl',len(attrs(a)),len(attrs(b)),'missing',set(attrs(a))^set(attrs(b)))
    u.save(logs/'pair.csv','key side lib bc declarations decorated alias noalias tbaa invariant '+' '.join(pats),data,task)
    u.save(logs/'attrs.csv','key side fn attrs calls',symbols,task)
def sha_bytes(blob):return hashlib.sha256(blob).hexdigest()
if __name__=='__main__':inspect(sys.argv[1])
