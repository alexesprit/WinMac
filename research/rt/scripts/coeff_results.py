"""Combine counter samples by order and check native and input identity."""
from coeff_time import *
from coeff_screen import write
sys.path.insert(0,str(root/'agx/scripts'))
from meta import fields as metas,info
from spill_view import assess
def evaluate(mode):
    measured=[];raw=[];cpu=[];native={}
    names={}
    for pilot in ('pilot-eight','pilot-join'):
        p=results/pilot
        for x in table(p/'results.csv'):
            lib=x['kind'];ar=lib+'.metallib.archive'
            obj=p/(ar+'.obj')
            body=info(obj)['main'];f=metas(obj)
            assert (p/(ar+'.bin')).read_bytes()==body
            row=[lib,len(body),f[0],f[3],*assess(body,f[3]),x['native']]
            assert native.setdefault(lib,row)==row
            identity=(sha(p/(lib+'.metallib')),x['native'])
            assert names.setdefault(lib,identity)==identity
    for s in host.stages:
        assert native[s][1:]==native[s+'-copy'][1:]
    assert native['msc'][1:]==native['msc-hoist'][1:]
    for k in profiles:
        a=both(k,256)
        cpu.append([k,*a[1:]])
        for family in ['time','joint']:
            for stage in host.stages:
                pairs={}
                for order in ['a','b']:
                    p=results/f'{family}-{stage}-{k}-{order}'
                    rec=table(p/'results.csv');trial=table(p/'device.csv')
                    assert len(rec)==(5 if family=='time' else 6)
                    def values(i):
                        v=[float(q['us']) for q in trial if int(q['index'])==i and int(q['trial'])>0]
                        assert len(v)==(8 if family=='time' else 7)
                        return v
                    ts={x['kind']:values(i) for i,x in enumerate(rec)}
                    for q in rec:
                        name=q['kind']
                        assert (sha(p/(name+'.metallib')),q['native'])==names[name]
                        assert q['sha292']==a[-1] and q['sha290']==a[-3]
                        assert q['overlaps']==q['err292']==q['err290']=='0'
                        def relative(parent):return median(100*(x/y-1) for x,y in zip(ts[name],ts[parent]))
                        parent=stage+'-local' if '-local-' in name else stage
                        row=[median(ts[name]),relative(stage),relative(parent)]
                        pairs.setdefault(name,[]).append(row)
                        raw.append([family,k,stage,order,name,parent,*[round(t,4) for t in row]])
                for name,data in pairs.items():
                    assert len(data)==2
                    measured.append([family,k,stage,name,*[round(median(t),4) for t in zip(*data)],round(data[0][2],3),round(data[1][2],3)])
    write(mode,'host.csv','key groups width visits useful steps tail unique290 hash290 unique292 hash292',cpu)
    write(mode,'metadata.csv','kernel bytes f0 f14 writes reads strictw strictr last shared slots over overlap sha',native.values())
    write(mode,'paired.csv','experiment case stage order kernel parent us vs_original vs_parent',raw)
    write(mode,'summary.csv','experiment case stage kernel us vs_original vs_parent parent_a parent_b',measured)
    print(len(cpu),'profiles',len(native),'programs',len(raw),'verified timings by order')
    for family,policy in [('time','-copy'),('time','-middle'),('time','-peel'),('time','-pred'),('joint','-local-middle'),('joint','-local-pred')]:
        for stage in host.stages:
            z={q[1]:q[6] for q in measured if q[0]==family and q[3]==stage+policy}
            print(family,stage+policy,'nonlong median',round(median(v for k,v in z.items() if k!='long'),2),'min',min(z.values()),'max',max(z.values()))
if __name__=='__main__':evaluate(sys.argv[1])
