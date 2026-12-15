"""Check the resource vector on all 770 original inputs. No execution or patching here."""
from select_screen import *
def roles(task):
    data=[]
    for r in rows(root/'agx/raw/library/census/plan.csv'):
        h=r['hash']
        z=pp.info(root/(r['path']+'.archive.obj'))
        q=base_of(z)
        mask=directory(z['__GPU_LD_MD'])[2]
        t=(root/'air/artifacts/corpus'/(h+'.ll')).read_text()
        body=t[t.index('\ndefine void @main('):].split('\n}\n',1)[0]
        names=sorted(set(x for x in re.findall(r'@air\.([a-z0-9_]+)',body) if 'texture' in x or 'sampler' in x or 'depth' in x))
        samples=sum(int(r[k]) for k in ('sample','compare','gather'))
        predicted=47 if samples else 48 if any('texture' in x for x in names) else 0
        got=47 if 47 in q else 48 if 48 in q else 0
        reads=sum(int(r[k]) for k in ('d2','array','d3','buffer'))
        writes=sum(1 for x in names if 'write_texture' in x)
        assert predicted==got and not mask
        if got==48 and not reads:assert writes
        data.append([h,r['lib'],samples,reads,writes,mask,predicted,got,len(z['relocs']),json.dumps(names)])
    save(logs/'roles.csv','key lib sampled reads write_kinds mask predicted measured reloc calls',data,task)
    print('roles',Counter((r[7],bool(r[3]),bool(r[8])) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    roles(task)
