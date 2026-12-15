"""Hold-out lengths. Predictions saved before checking the GPU metadata."""
from meta_trials import *
arrays_held={
 ('shared',t):[68,69,74,75,91,130,259,1025,2052] for t,b in types
}
for t,b in types:arrays_held['private',t]=[4,7,8,10,12,14,15,18,19,21,29,30,31,33,34,35,37,47,49,68,69,110,111,124,125,130,258]
live_held={'uint':[9,11,26,35,49,67,89,105,113,117,119,130,131,133,134,135,137,139,140,141,145,147,151,155,159,161,202,279],
           'ushort':[9,11,26,35,49,67,89,105,113,117,119,233,246,247,249,250,251,253,254,255,257,258,259,261,263,268,279,317]}
def collection():
    yield from arrays(False,arrays_held)
    yield from pressure(False,live_held)
def ceiling(x,alignment=16):
    return (x+alignment-1)//alignment*alignment
def forecast(key):
    kind,t,num=key.split('-');count=int(num);b=dict(types)[t]
    if kind=='shared':
        return [-1,0,ceiling(count*b,4),ceiling(count*b)]
    if kind=='private':
        size=0 if (t!='uchar' and count*b<=64) or count==1 else ceiling(count*b+4)
        return [-1,size,0,0]
    cap=124 if t=='uint' else 248
    size=0 if count<=cap else ceiling((count-cap)*b+(4 if t=='uint' else 0))
    return [min(126,count+2) if t=='uint' else -1,size,0,0]
def check(mode):
    pred=[[k,*forecast(k)] for k,s,f in collection()]
    save(n/'predicted.csv','key f0 f14 f28 api',pred,'run' if mode=='predict' else 'audit')
    if mode=='predict':
        print(len(pred),'predictions, -1 denotes unspecified')
        return
    result=[]
    seen=set()
    for name in ['arrays','pressure','arrays-small','pressure-small','held']:
        if name=='held':
            data=[]
            for key,s,f in collection():
                data.append(dispatch(mode,key,s,f))
                if mode=='run':print(key,flush=True)
            save(n/'held.csv',header,data,mode)
        for z in rows(n/(name+'.csv')):
            key=z['key']
            assert key not in seen;seen.add(key)
            expected=forecast(key)
            actual=[int(z[t]) for t in ['f0','f14','f28','shared']]
            assert z['f14']==z['f41'] and int(z['side2'])*4==actual[2]
            fail=sum(x!=-1 and x!=y for x,y in zip(expected,actual))
            result.append([name,key,*expected,*actual,fail])
    save(n/'checks.csv','trial key p0 p14 p28 p_api f0 f14 f28 api misses',result,mode)
    print('verified',len(result),'errors',sum(row[-1] for row in result))
    print([q for q in result if q[-1]][:12])
if __name__=='__main__':check(sys.argv[1])
