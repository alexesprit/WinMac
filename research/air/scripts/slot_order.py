"""Separate the ordering of AIR declarations from the list of constant states."""
from slot_static import *
import slot_native
def permute(t,adj,reverse_list):
    decls=re.findall(r'^@__air_sampler_state.*$',t,re.M)
    names,=re.findall(r'^!air\.sampler_states = !\{(.*)\}$',t,re.M)
    assert len(decls)==len(names.split(', '))==4
    if adj:
        chunk='\n'.join(decls)
        assert t.count(chunk)==1
        t=t.replace(chunk,'\n'.join(decls[::-1]))
    if reverse_list:
        assert t.count(names)==1
        t=t.replace(names,', '.join(names.split(', ')[::-1]))
    return t
orderings={'globals':(True,False),'list':(False,True),'both':(True,True)}
def compile_all(task):
    records=[]
    for key in lighting:
        src=library(key+'-static').with_suffix('.input.ll').read_text()
        ref=library(key+'-msc')
        for name in ['slots','static',*orderings]:
            p=library(key+'-'+name)
            if name in orderings:
                text=permute(src,*orderings[name])
                u=convert(task,p,ref.read_bytes(),ref.with_suffix('.ll').read_text(),text)
                assert u.count('!"air.sampler_state"')==4
            records.append([key,name,sha(ref),sha(p),sha(p.with_suffix('.ll'))])
    write(log/'order.csv','program mode reference lib text',records,task)
def object_of(key,name):
    return lp.ac.u.info(lp.ac.u.native_path(library(key+'-'+name)).with_suffix('.obj'))
def study(task):
    sites=[];summaries=[]
    for key in lighting:
        ref=library(key+'-msc')
        _,uses=base_of(ref.with_suffix('.ll').read_text(),4)
        a,b=[object_of(key,v) for v in ['slots','static']]
        pairs=list(zip(a['main'],b['main']))
        changes=[j for j,(x,y) in enumerate(pairs) if x!=y]
        assert len(a['main'])==len(b['main']) and len(changes)==sum(uses.values())
        assert Counter(a['main'][q]&15 for q in changes)==uses
        for j in changes:
            x,y=pairs[j]
            op=a['main'][j-5:j+3]
            assert (x^y)==3 and j%2 and op[0]&15==15 and op[1]==12+int((x&15)==1)
            sites.append([key,j-5,j,op.hex(),x&15,y&15,op[1]])
        for k in orderings:
            c=object_of(key,k)
            for label,z in [('slots',a),('static',b)]:
                s=[int(c[w]==z[w]) for w in ['main','prefix','__GPU_METADATA','__GPU_LD_MD','__GPU_STATS_MD','relocs']]
                d=sum(x!=y for x,y in zip(c['main'],z['main']))
                summaries.append([key,k,label,len(c['main']),d,*s,sha(c['main']),sha(c['obj'])])
                print(key,k,label,d,*s)
    write(log/'lighting-sites.csv','program pc changed window direct constant opcode',sites,task)
    write(log/'order-checks.csv','program mode reference bytes diff main prefix md loader stats relocs digest object',summaries,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for action in steps:
        if action=='native':slot_native.examine(task,'order')
        else:{'build':compile_all,'check':study}[action](task)
