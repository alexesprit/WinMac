"""Recalculate the whole Gather evidence from saved GPU, CPU and clock samples."""
from whole_device import *
def read(f):return list(csv.DictReader(f.open()))
def intervals(p):
    log=(p/'run.log').read_text()
    rows_=read(p/'times.csv')
    line,=re.findall(r'^sync (.*)$',log,re.M)
    vals=line.split()
    c0,c1,g0,g1,t0,t1,num,den=map(int,vals[:8])
    us,factor=[float(t.split('=')[-1]) for t in vals[8:]]
    elapsed=(t1-t0)*num/den*1e-3
    pair=(c1-c0)*1e-3
    scale=pair/(g1-g0)
    assert 0.96*elapsed<pair<1.01*elapsed and 0<us<elapsed*1.01
    errors=abs(scale-factor)>1e-9
    n=8 if 'copies 8' in log else 1
    last=g0;overlap=0;total=0.
    for x in rows_:
        lo,hi=int(x['begin']),int(x['end'])
        assert g0<=lo<hi<=g1
        overlap+=lo<last;last=hi
        dt=(hi-lo)*scale
        total+=dt
        errors|=abs(dt/n-float(x['us']))>0.0001
    return overlap,errors,round(total,3),round(us,3),round(elapsed,3)
def controls():
    with (r/'clock.csv').open('w') as out:
        w=csv.writer(out);w.writerow('test overlaps bad_scale measured_us command_us wall_us'.split())
        for label in ['time-pilot1','time-pilot2','batch-pilot0','batch-pilot1']:
            res=intervals(r/label)
            print(label,*res)
            assert res[1]==(label=='time-pilot1')
            assert (res[0]>0)==label.startswith('batch')
            w.writerow([label,*res])
    for m,needle in enumerate(['cross-lane-alias','texture-bounds','float-to-uint','cross-lane-alias'],90):
        z=(r/f'reject{m}.txt').read_text()
        assert needle in z and z.splitlines()[1]=='2'
def group(tag):
    p=r/tag;src=a/tag
    meta=json.loads((p/'meta.json').read_text());h=meta['hash']
    order=meta['order'];mode=meta['mode']
    v=read(p/'times.csv')
    assert len(v)==(1+meta['reps'])*len(order)
    assert all(int(x['trial'])==i//len(order) and int(x['index'])==(i//len(order)+i%len(order))%len(order) and float(x['us'])>0 for i,x in enumerate(v))
    trace=(r/(tag+'.txt')).read_text().splitlines()
    assert trace[1]=='0' and 'bad=0 nonuniform=0' in trace[2]
    assert (p/'run.log').read_text().count('width=32 shared=0')==len(order)
    if tag.startswith('serial'):
        overlap,bad,measured,command,wall=intervals(p)
        assert not overlap and not bad and measured<=command*1.01
    counts=read(r/(tag+'.csv'))
    assert len(counts)==232 and counts[223]['hits']=='0'
    host=sum(int(x['hits'])>0 for x in counts)
    hashes={t['build']:t for t in read(p/'native.csv')}
    out=[]
    start=order.index('msc')
    values={k:{int(x['trial']):float(x['us']) for x in v if int(x['index'])==j and int(x['trial'])} for j,k in enumerate(order)}
    for i,k in enumerate(order):
        b=src/(k+'.metallib');ar=Path(str(b)+'.archive');main=Path(str(ar)+'.bin')
        rec=hashes[k]
        assert sha(b)==rec['library']==meta['libraries'][k]
        assert sha(ar)==rec['archive'] and sha(main)==rec['native']
        if k=='msc':assert sha(main)==rows[h]['nativehash']
        if k=='early':assert rec['native']==hashes['msc']['native']
        if k=='direct':assert sha(main)==sha(direct/(h+'-rt.metallib.archive.bin'))
        eq=bad=cnt=0;maxrel=0.;dev=0
        for idx in range(281,291):
            obj=p/f'gpu-{i}-{idx}.bin';ref=src/f'ref-{idx}.bin'
            assert obj.stat().st_size==ref.stat().st_size
            if mode<=1 and meta['n']==1024:assert sha(ref)==sha(a/(h[:4]+'-full'+str(mode))/ref.name)
            cnt+=obj.stat().st_size//4
            if sha(obj)==sha(ref):eq+=1
            else:
                x=errors(ref.read_bytes(),obj.read_bytes());bad+=x[1]+x[2];maxrel=max(maxrel,x[3])
            dev+=sha(obj)!=sha(p/f'gpu-{start}-{idx}.bin')
        med=statistics.median(values[k].values())
        ratio=statistics.median(100*(t/values['msc'][i]-1) for i,t in values[k].items())
        assert abs(med-float(rec['us']))<0.001
        out.append([tag,h,mode,host,k,cnt,eq,bad,maxrel,dev,round(med,4),round(ratio,3),rec['native']])
    return out
def save(tags,name):
    results=[]
    with (r/(name+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('tag hash mode blocks build words equal_textures cpu_large_or_nonfinite max_relative msc_different_textures us paired_pct native'.split())
        for tag in tags:
            rows_=group(tag);w.writerows(rows_);results.extend(rows_)
            print(tag,' '.join('%s %.1f/%+.1f'%(x[4],x[-3],x[-2]) for x in rows_),sum(x[-4] for x in rows_),flush=True)
    return results
def first():
    controls()
    for prefix in ['whole','serial']:
        result=save([prefix+'-'+h[:4]+'-'+('p' if prefix=='whole' else '')+str(m)+'-'+str(rev) for h in (g,other) for m in (0,1) for rev in [0,1]],prefix)
        assert len(result)==24 and all(row[6]==10 and not row[9] for row in result)
if __name__=='__main__':first()
