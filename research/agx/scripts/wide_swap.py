"""Test whole-body predictions, then execute same-size swaps only."""
from tg_wide import *
from wide_decode import hits,predict
def validate(rows,execute):
    model={n:f for extra in [False,True] for n,_,f in definitions(rows,extra)}
    label='wide'+str(rows)
    with (base/'raw'/(label+('-swaps' if execute else '-predictions')+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('source target length changes match sha256'.split())
        count=swaps=0
        for name in model:
            k=int(name.split('_')[-1])
            mode=name[6]
            start=f'twide_{mode}{rows}_0'
            donor=raw(name)
            matched=(predict(raw(start),mode,k)==donor and [p[1:] for p in hits(donor)]==[(mode,k)])
            count+=int(matched)
            seed=64 if mode=='w' and k>=64 else 0
            x=f'twide_{mode}{rows}_{seed}'
            before=raw(x)
            diff=changes(before,donor)
            sha=''
            if execute and matched and seed!=k:
                edit=predict(before,mode,k)
                assert edit==donor and len(edit)==len(before)
                arc=(out/(x+'.archive')).read_bytes()
                assert arc.count(before)==1
                path=out/(x+'-via-word-'+name+'.archive')
                path.write_bytes(arc.replace(before,edit))
                sha=check(x,path,'whole',model[name],'load',path.with_suffix('.out'))
                assert (out/(x+'.whole.out')).read_bytes()!=path.with_suffix('.out').read_bytes()==(out/(name+'.whole.out')).read_bytes()
                swaps+=1
            w.writerow([x,name,len(donor),' '.join(f'{i}:{a:02x}>{b:02x}' for i,a,b in diff),int(matched),sha])
        print(rows,len(model),'matches',count,'executed',swaps)
if __name__=='__main__':
    for rows in [64,16]:validate(rows,'execute' in sys.argv)
