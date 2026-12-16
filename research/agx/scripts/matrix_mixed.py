"""Can legal compiler variants identify each 16-bit operand independently?"""
from matrix_exchange import *
from types import FunctionType
def plan(kind):
    rows=[];types={}
    for x,y in ('hh','hb','bh','bb'):
        for add in [0,1]:
            for mode in [0,4]:
                w=8 if kind=='sg'else 16
                name=f'mix{x}{y}{add}{mode}'
                types[name]=(x,y)
                rows.append([name,kind,x,'f',w,w,w,1,add,mode,0])
    return rows,types
def mixed(cases):
    text=metal([])
    text=once(text,'template<typename T,typename V,int Count','template<typename T,typename U,typename V,int Count')
    text=once(text,'auto a=(device T*)p,b=(device T*)(p+4096);','auto a=(device T*)p; auto b=(device U*)(p+4096);')
    text=once(text,'simdgroup_matrix<T,8,8> l,r;','simdgroup_matrix<T,8,8> l; simdgroup_matrix<U,8,8> r;')
    text=once(text,'template<typename L,typename R,int M','template<typename L,typename U,typename R,int M')
    text=once(text,'T b((device L*)','tensor<device U,dextents<int,2>,tensor_inline> b((device U*)')
    types={'b':'bfloat','h':'half'}
    for name,kind,x,u,m,n,k,_,add,mode,coop in cases:
        t=types[x]+','+types[name[4]]+',float,'
        if kind=='sg':op=f'simdTile<{t}1,{add},{mode}>(p,o,lane)'
        else:op=f'tensorTile<{t}{m},{n},{k},{add},false,{int(mode==4)}>(p,o)'
        text+='kernel void '+name+'(IO){'+op+';}\n'
    return text
def make(task,tag,kind,step):
    cases,types=plan(kind)
    d,l=dirs(task,tag)
    compile=FunctionType(build.__code__,dict(build.__globals__,metal=mixed))
    if step=='refused':
        assert (d/'ladder.metal').read_text()==mixed(cases)
        assert 'error:'in (l/'compile.log').read_text() and not (l/'build.json').exists()
        return
    out,log=compile(task,tag,cases)
    if step=='build':return
    if step=='swap':
        pairs0=[('one',n,n[:p]+n[p].replace('h','b')+n[p+1:])for n in types for p in [3,4]if n[p]=='h']
        main(task,tag+'sw',tag,pairs0,{r[0]:r for r in cases},types)
        return
    assert step=='run'
    if task=='run':held=view_combo.lock()
    saved=[]
    for r in cases:
        name=r[0];path=d/(name+'.archive')
        f=FunctionType(execute.__code__,dict(execute.__globals__,inputs=lambda x,seed:stimulus(x,1,types[x[0]])))
        err=f(task,r,d,l,name,path,'write',None,0)
        b,obj,rel=extract(task,path,d/name)
        saved.append([name,*types[name],err,len(b),rel,sha(path),sha(d/(name+'.bin')),sha(d/(name+'.out'))])
    save(l/'controls.csv','name left right wrong_bytes size reloc archive code result',saved,task)
    print(len(saved),'controls',sum(r[3]for r in saved),'wrong')
if __name__=='__main__':
    task,tag,kind,step=sys.argv[1:];locations(task);make(task,tag,kind,step)
