"""Verify predictions before execution; reject edits not identical to compiler output."""
from tg_fields import *
from tg_decode import candidates,replace_word,forms
def verify(model):
    result=collections.Counter()
    for name in model:
        _,mode,k=name.split('_')
        hits=list(candidates(raw(name)))
        assert len(hits)==1 and hits[0][1:]==(mode,int(k)),(name,hits)
        result[mode]+=1
    print(dict(result))
    controls=[p for p in out.glob('*.bin') if p.stem[:1] in 'fh' or p.stem.startswith('sy_')]
    other={p.stem:list(candidates(p.read_bytes())) for p in controls}
    print('other controls',len(other),'hits',[(n,x) for n,x in other.items() if x][:10])
def execute(model):
    with (base/'raw/tgo-swaps.csv').open('w',buffering=1) as f:
        writer=csv.writer(f)
        writer.writerow('source target at displacement changed_words sha256'.split())
        for mode in forms:
            x='tm_'+mode+'_0'
            initial=raw(x)
            i,_,_=next(candidates(initial))
            arc=(out/(x+'.archive')).read_bytes()
            assert arc.count(initial)==1
            reference=out/(x+'.whole.out')
            check(x,out/(x+'.archive'),'whole',model[x],'load',reference)
            for k in [1,2,4,8,16,32,*held]:
                y=f'tm_{mode}_{k}'
                target=replace_word(initial,i,k)
                assert target==raw(y),(x,y,changes(target,raw(y)))
                path=out/(x+'-via-tg-'+y+'.archive')
                path.write_bytes(arc.replace(initial,target))
                file=path.with_suffix('.out')
                got=check(x,path,'whole',model[y],'load',file)
                before,after=[memoryview(p.read_bytes()).cast('I') for p in (reference,file)]
                differences=[i for i,(l,r) in enumerate(zip(before,after)) if l!=r]
                assert differences==(sorted([8*32,8*(k^32)]) if mode[0]=='w' else list(range(0,512,8)))
                writer.writerow([x,y,i,k,len(differences),got])
            print(mode,'passed')
if __name__=='__main__':
    model={n:f for split in [False,True] for n,_,f in definitions(split,'whole')}
    verify(model)
    if 'execute' in sys.argv:execute(model)
