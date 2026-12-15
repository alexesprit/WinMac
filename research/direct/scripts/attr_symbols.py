"""Alpha-conversion with type names, globals, metadata and declaration ABI fixed."""
from attr_order import *
token=r'[-\w.$]+'
definitions=re.compile(r'^  %('+token+r') =|^('+token+r'):',re.M)
references=re.compile(r'%('+token+r')|^('+token+r'):',re.M)
def style(s,anonymous='avb',label='sym'):
    t=name(s)
    start=t.index('define void @main(');end=t.index('\n}',start)
    body=t[start:end]
    args=re.findall(r'%('+token+r')(?=[,)])',body.splitlines()[0])
    assert 4<=len(args)<=10
    names=[('a',x) for x in args]+[('v',x) if x else ('b',y) for x,y in definitions.findall(body)]
    assert len(set(x for _,x in names))==len(names)
    mapping={};counter=0
    named_types=set(re.findall(r"^%("+token+r") = type ",t[:start],re.M))
    for i,(kind,x) in enumerate(names):
        if kind in anonymous:
            mapping[x]=str(counter);counter+=1
        else:
            mapping[x]=label+kind+str(i)
    def one(m):
        if m[1]:
            if m[1] not in mapping:
                assert m[1] in named_types,m[1]
                return m[0]
            return '%'+mapping[m[1]]
        return mapping[m[2]]+':'
    return t[:start]+references.sub(one,body)+t[end:]
def transforms(key,s,mode):
    if mode=='symbols':
        yield 'unnamed',style(s)
        yield 'neutral',style(s,'')
    elif mode=='split':
        for tag,keep in [('onlyargs','vb'),('onlyblocks','va'),('onlyvalues','ab')]:
            yield tag,style(s,keep)
        yield 'rename',style(s,'','zzz')
    else:raise ValueError(mode)
def panel_names(task,mode):
    data=[]
    for key,geom,l,r in jobs():
        s=read(l)
        canonical=assemble(style(s))
        table=attrs(s)
        for tag,t in transforms(key,s,mode):
            assert assemble(style(t))==canonical
            data.append(generate(task,key,tag,l,t,table)+[sha_bytes(canonical)])
            assert assemble(style(read(path(key,tag))))==canonical
        print(key,len(data),flush=True)
    u.save(logs/(mode+'.csv'),'key variant source lib bc attrs fmf nowrap_exact calls normalized',data,task)
if __name__=='__main__':panel_names(*sys.argv[1:])
