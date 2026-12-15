"""Read the diagnostic word on a real device. Never benchmark these variants."""
from prefix_wcpu import *
from prefix_device import replay as host_api
def inputs(h,policy):
    pool={}
    for stage in ('msc','direct'):
        archive={z['name']:z for z in table(watch/(stage+'-arch.csv'))}
        for edit,key in [(False,'parent'),(True,'all')]:
            name=stem(h,policy,edit)
            record=archive[name]
            path=library(name,stage)
            assert sha(path)==record['library'] and sha(Path(str(path)+'.archive.bin'))==record['native']
            assert (record['groups'],record['tg'])==('32','0')
            pool[stage+'-'+policy+'-'+key]=path
    return pool
class Cache:
    def __truediv__(self,name):
        if name.startswith('libraries-'):return scratch/name
        return host_api.atlas/name
def sample(mode,h,policy):
    libs=inputs(h,policy)
    data=[]
    manifest=table(watch/(h+'-'+policy+'-host.csv'))
    for i,case in enumerate(choices(policy)):
        proof=verify_word('audit',h,policy,case)
        assert list(manifest[i].values())==[h,case,*map(str,proof)]
        env=dict(vars(host_api),atlas=Cache(),pool=lambda _:libs,ledger=watch,admit_multi=lambda *_:[proof])
        raw=FunctionType(host_api.submit.__code__,env)(mode,h,policy+'-'+case,1,'check')
        assert len(raw)==4
        data.extend([[h,case,*r] for r in raw])
        print(h[:4],case,proof[2],proof[3][:12],flush=True)
    summary(mode,'watch/'+h+'-'+policy+'-device','hash label '+' '.join(host_api.typed_device.fields[:14]),data)
if __name__=='__main__':
    mode,policy=sys.argv[1:3]
    for h in ids(policy,sys.argv[3:]):sample(mode,h,policy)
