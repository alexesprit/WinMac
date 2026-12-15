"""Confirm narrow result selectors and sampler masks after directory displacement."""
from select_context import *
def narrow(task):
    data=[]
    for op in ['sample','gather']:
        k=f'ctx-{op}-half-';x=info(k+'0');y=info(k+'15')
        rows0=[row for row in rows(logs/'contexts-diff.csv') if row['op']==op and row['variant']=='half']
        assert len(rows0)==16
        for site,row in enumerate(rows0):
            j=int(row['pc']);w=bytes.fromhex(row['window'])
            assert x['main'][j:j+8]==w and w[0]&15==7 and w[5]&15==site and int(row['xor'])==15
            order=list(range(16));order[site]^=15
            out=swap(task,k+'edit'+str(site),k+'0','main',j+5,y['main'][j+5:j+6],model(op,order),driver(op,0))
            data.append([op,site,*out])
    save(logs/'narrow.csv','op site '+head,data,task)
    print('half',len(data))
def moved(task):
    data=[]
    for op,via in matrix:
        src=ident(op,via,'mode-attr')
        label=ident(op,via,'shift-sparse')
        order=[1,4,10,15]
        code,ref=form(op,via,'attr',order)
        r=run_case(task,label,code,ref,driver(op,via))
        x=info(src);y=info(label)
        assert {k for k in x if x[k]!=y[k]}=={'obj','__GPU_LD_MD','__GPU_STATS_MD'}
        for u,v,choices in [(src,label,order),(label,src,list(range(4)))]:
            key='moved-'+u
            b=info(u)['__GPU_LD_MD'];d=info(v)['__GPU_LD_MD']
            _,off,ms,_,_=directory(d)
            assert off==168 and ms==sum(1<<i for i in choices) and b[:off]+d[off:off+2]+b[off+2:]==d
            out=swap(task,key,u,'__GPU_LD_MD',off,d[off:off+2],model(op,choices),driver(op,via))
            data.append([op,via,*r,*out])
    save(logs/'moved.csv','op via '+' '.join('new_'+name for name in heading.split())+' '+head,data,task)
    print('moved',len(data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    narrow(task);moved(task)
