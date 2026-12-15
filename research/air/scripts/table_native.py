"""Audit the expected number of candidate memory windows. No general decoding."""
from table_repeat import *
from statistics import median
def record(task):
    data=[];diffs=[]
    for n in amounts:
        for m in scopes:
            held=sections(case(n,m,'cached'))
            for k in arms:
                e=case(n,m,k)
                d=sections(e);b=d['main']
                kinds=Counter()
                for i in range(0,len(b)-7,2):
                    x=b[i:i+8]
                    if x[0]&15!=15 or x[2]&63!=3:continue
                    key=(x[4]>>7, ((x[4]>>5)&3)+1, x[4]&7)
                    kinds[key]+=1
                    data.append([n,m,k,i,x.hex(),*key])
                expected={(0,1,1):1}
                if k=='constant':expected[(0,1,0)]=n
                else:
                    expected[(1,1,0)]=n
                    expected[(0,2,0)]=n if k=='device' else 1
                assert kinds==expected,(n,m,k,kinds)
                diffs.append([n,m,k,kinds[(0,2,0)],kinds[(1,1,0)],kinds[(0,1,0)],
                              len(b),len(d['prefix']),*[int(d[key]==held[key]) for key in ('main','prefix','__GPU_METADATA','relocs')]])
    save(notes/'windows.csv','n scope tag pc sample high width low',data,task)
    save(notes/'counts.csv','n scope tag pointer indirect direct bytes prefix main_match pre_match md_match reloc_match',diffs,task)
    print('candidate total',len(data),'flag vs cached',Counter((x[0],*x[-4:]) for x in diffs if x[2]=='flag'))
def paired(task):
    rows=[]
    for g in [4096,512]:
        t=read(notes/'times'/f'capture-{g}.csv')
        for n in amounts:
            for k in arms[1:]:
                a=[row for row in t if int(row['n'])==n and row['tag']==k]
                assert {(x['mode'],int(x['reverse'])) for x in a}=={(m,r) for m in scopes for r in [0,1]} and len(a)==8
                vals=[float(x['paired']) for x in a]
                rows.append([g,n,k,median(float(x['base']) for x in a),median(float(x['us']) for x in a),
                             median(vals),min(vals),max(vals),sum(v<0 for v in vals),sum(int(x['wins']) for x in a)])
    save(notes/'effects.csv','groups n tag base us paired min max improved wins',rows,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    record(task);paired(task)
