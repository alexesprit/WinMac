"""Can ordinary shader output expose the value selected for a live sampler?"""
from sampler_link import *
def case(way,tags):
    return 'value-'+way+'-'+'-'.join(tags)
def shader_values(way,tags):
    if len(tags)==2:code,ref=prog('direct',way,tags)
    else:code,ref=many('direct',way,tags)
    other={'slot':'other','heap':'state.v[1].sm','lane':'state.v[(i&3u)].sm'}[way]
    vals=['sm',other]+[f'sampler{j}' for j in range(2,len(tags)+1)]
    # Only the first lane of the existing result tail is needed per value.
    assert len(vals)<=9
    stmt=['    if(i==0){']
    for j,expr in enumerate(vals):
        stmt.append(f'        ((device ulong *)out)[{320+j}]=as_type<ulong>({expr});')
    stmt.append('    }')
    return code[:-2]+'\n'.join(stmt+['}','']),ref
def compile_values(task):
    rows0=[]
    for way in ['heap','slot']:
        tags=['en','rl'];key=case(way,tags)
        s,_=shader_values(way,tags)
        f=samples/(key+'.metal');dst=f.with_suffix('.metallib');log=results/(key+'.build')
        if task=='run' and not log.exists():
            f.write_text(s)
            cmd=['metal','-fmodules-cache-path='+str(samples/'modules'),'-std=metal4.0','-mmacosx-version-min=26.0',
                 '-fmetal-math-mode=safe',f,'-o',dst]
            r=sp.run(cmd,capture_output=True)
            log.write_bytes(str(r.returncode).encode()+b'\n'+r.stderr+r.stdout)
        assert f.read_text()==s
        status=int(log.read_bytes().splitlines()[0])
        print(key,status,log.read_text()[2:346])
        assert dst.exists()==(status==0)
        if not status:
            ll=dst.with_suffix('.ll')
            if task=='run' and not ll.exists():ll.write_text(air.render(air.unwrap(dst.read_bytes())))
        rows0.append([key,sha(f),status,sha(log),sha(dst) if dst.exists() else ''])
    save(results/'value-pilot.csv','key source status log lib',rows0,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    compile_values(task)
