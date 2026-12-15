"""Differentiate constant threadgroup read and write offsets in word units."""
from sync import *
train=[0,1,2,3,4,8,16,31,32,33,48,63]
held=[5,11,15,17,25,38,41,42,55,57,60,62]
def definitions(extra=False,key='lanes'):
    for store,redundant in itertools.product([False,True],[False,True]):
        for k in (held if extra else train):
            name=f'tm_{"w" if store else "r"}{int(redundant)}_{k}'
            src='tmp[i]=as_type<uint>(a); threadgroup_barrier(mem_flags::mem_threadgroup);'
            if store:
                src+=f' if (i==0) tmp[{k}]=as_type<uint>(b); threadgroup_barrier(mem_flags::mem_threadgroup); out[8*i]=tmp[i^32];'
            else:src+=f' out[8*i]=tmp[{k}];'
            if redundant:src+=' out[8*i+1]=as_type<uint>(b); out[8*i+2]=as_type<uint>(c);'
            def model(i,a,b,c,k=k,store=store,saved=redundant):
                data=datasets[key]
                word=data[0][1] if store and i^32==k else data[i^32 if store else k][0]
                return [bits(word)]+([bits(b),bits(c)] if saved else [])
            yield name,src,model
if __name__=='__main__':
    more='--held' in sys.argv
    label='tgo-held' if more else 'tgo'
    generate(definitions(more),('lanes',),label=label)
    analyze(label)
