"""Short, ordered MTL timestamp comparison. Reuse the separate Gather output snapshots."""
from resolve_first import *
import statistics
def build_timer():
    s=(root/'rt/artifacts/whole/serial.mm').read_text()
    s=s.split('#ifdef WHOLE_COUNTERS\n')[1].split('#else')[0]
    assert 'int(runs+count)' in s and 'auto snap=' in s
    s=s.replace('groups==1024','groups==256').replace('if(idx==285 || idx==290)','if(idx==294)')
    s=s.replace('setBytes:s length:sizeof(s)','setBytes:dynamic length:sizeof(dynamic)')
    src=(dest/'device.mm').read_text().replace('resolve_inputs.hpp','observed.hpp').replace('#include "whole_time.inc"',s)
    (ob/'timer.mm').write_text(src)
    sp.run(['xcrun','clang++','-O2','-std=c++17','-fobjc-arc','-DWHOLE_COUNTERS','-I',rt,'-I',dest,'-framework','Foundation','-framework','Metal',ob/'timer.mm','-o',ob/'timer'],check=True)
def jobs():
    return [(s,k,paths[s] if k=='original' else ob/(s+'-'+k+'.metallib')) for s in stages for k in ['original','first']]
def measure(tag,m,items,exe=ob/'timer',admit=True):
    if admit:assert check_first('first-'+str(m))
    run=rr/tag;run.mkdir()
    assert len(items) in (2,3,4)
    args=[exe,run,dest/(focus+'.slots'),str(m),'256',str(48//len(items)-1)]
    for stage,kind,path in items:
        f=run/(stage+'-'+kind+'.metallib')
        shutil.copyfile(path,f);args.append(f)
    info=dict(argv=list(map(str,args)),timer=sha(exe),mode=m,jobs=[(x,y,sha(z)) for x,y,z in items])
    (run/'run.json').write_text(json.dumps(info))
    with (run/'device.csv').open('w') as o,(run/'device.log').open('w') as e:
        sp.run(args,stdout=o,stderr=e,check=True,timeout=120)
    with (run/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in args[6:]]],stdout=log,stderr=log,check=True)
def timings(tag):
    run=rr/tag;info=json.loads((run/'run.json').read_text())
    m=info['mode'];jobs=info['jobs'];n=len(jobs)
    table=list(csv.DictReader((run/'device.csv').open()))
    assert len(table)==48 and 'copies 8' in (run/'device.log').read_text()
    overlap=0
    for i,z in enumerate(table):
        trial,pos=divmod(i,n)
        assert (int(z['trial']),int(z['position']),int(z['index']))==(trial,pos,(trial+pos)%n)
        assert float(z['us'])>0 and int(z['end'])>int(z['begin'])
        if i and int(z['begin'])<int(table[i-1]['end']):overlap+=1
    summary=[]
    for i,(s,k,dig) in enumerate(jobs):
        f=run/(s+'-'+k+'.metallib');assert sha(f)==dig
        assert (run/f'gpu-{i}-294.bin').read_bytes()==reference(256,m)
        native=Path(str(f)+'.archive.bin')
        z=[float(r['us']) for r in table if int(r['index'])==i]
        assert len(z)==48//n
        med=statistics.median(z)
        summary.append([tag,m,s,k,len(z),min(z),med,max(z),overlap,native.stat().st_size,sha(native)])
        print(tag,s,k,round(med,3),'overlap',overlap,flush=True)
    with (run/'results.csv').open('w') as file:
        w=csv.writer(file);w.writerow('tag mode stage variant n min med max overlaps size native'.split());w.writerows(summary)
    return summary
if __name__=='__main__':
    if 'build' in sys.argv:build_timer()
    if sys.argv[1]=='run':
        for m in map(int,sys.argv[2:]):
            for side in ['fwd','rev']:
                tag=f'time-{m}-{side}'
                measure(tag,m,jobs()[::1 if side=='fwd' else -1])
                timings(tag)
    if sys.argv[1]=='audit':
        for t in sys.argv[2:]:timings(t)
