"""Use only attributes from the earlier typed declaration of that exact symbol."""
from attr_native import *
def components(key,orig,new,mode):
    s=read(orig);a=attrs(s)
    def thin(remove):
        return {fn:(' '.join(t for t in spec.split() if t not in remove) if fn.startswith('air.') else spec)
                for fn,spec in a.items()}
    if mode=='groups':
        for label,words in [('pure','readnone'),('memory','argmemonly readonly writeonly'),
                            ('diverge','convergent'),('unwind','nounwind')]:
            table=thin(words.split())
            yield 'omit-'+label,orig,change(s,table),table
        for tag in ('neither','loop-nolsr'):
            lib=path(key,tag)
            t=read(lib)
            yield tag+'-decl',lib,change(t,a),a
def group(task,mode):
    tested={q['key'] for q in u.rows(logs/'control-native-all.csv') if q['variant']=='left-plain' and q['same']!='left'}
    data=[]
    for key,geom,l,r in jobs():
        if key not in tested:continue
        for tag,p,s,table in components(key,l,r,mode):
            data.append(generate(task,key,tag,p,s,table))
        print(key,len(data),flush=True)
    assert data
    u.save(logs/(mode+'.csv'),'key variant source lib bc attrs fmf nowrap_exact calls',data,task)
if __name__=='__main__':group(*sys.argv[1:])
