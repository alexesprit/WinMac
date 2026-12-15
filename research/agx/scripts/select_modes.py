"""Check the additional byte-1 bit under controlled context changes."""
from select_predict import *
def shapes():
    for op,via in matrix:
        for label in ['odd','bounds','group','attr','half','halfuv','trail']:
            if op=='compare' and label in ('half','halfuv'):continue
            yield op,via,label
def form(op,via,label,order):
    text=msl(op,via,order,sorted(order))
    tab={'odd':('if ((i&1u)==0u)return;',lambda i:i%2==0),
         'bounds':('if(i>=37u)return;',lambda i:i>=37),
         'group':('if(i>=32u)return;',lambda i:i>=32),
         'trail':('if(i==37u)return;',lambda i:i==37)}
    if label in tab:
        cond,skip=tab[label]
        text=text.replace(') {\n',') {\n    '+cond+'\n')
        assert text.count(cond)==1
    else:
        skip=lambda i:False
        if label=='attr':text=text.replace('kernel void','[[max_total_threads_per_threadgroup(64)]] kernel void')
        elif label=='half':text=text.replace('texture2d<float>','texture2d<half>')
        elif label=='halfuv':
            text=text.replace('float2((','float2(half2((')
            text=text.replace('f)).x','f))).x') if op=='gather' else text.replace('f),level','f)),level')
        else:raise ValueError(label)
    ref=bytearray(model(op,order))
    for t,j,i in itertools.product(range(2),range(len(order)),range(64)):
        if skip(i):
            idx=(18*t+j)*256+i*4;ref[idx:idx+4]=b'\xcc'*4
    return text,bytes(ref)
def detect_more(b):
    for j in range(0,len(b)-7,2):
        if b[j]&15==15 and b[j+1]&7 in (4,5,6) and b[j+2]&31==18:
            yield j,b[j:j+8].hex(),b[j+5]&15
def tests(task,jobs,group,func):
    data=[]
    for op,via,label in jobs:
        key=ident(op,via,'mode-'+label)
        code,ref=func(op,via,label,[0,1,2,3])
        r=run_case(task,key,code,ref,driver(op,via))
        b=info(key)['main']
        found=list(detect_more(b))
        modes=[b[pc+1] for pc,h,rank in found]
        print(key,len(b),modes,[v for _,_,v in found],flush=True)
        data.append([op,via,label,*r,json.dumps(found),json.dumps(modes)])
    save(logs/(group+'.csv'),'op via label '+heading+' candidates modes',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    tests(task,shapes(),'modes',form)
