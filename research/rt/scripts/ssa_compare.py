"""Cross-check actual compiler products, count changed intrinsics, and compare archives."""
from ssa_series import *
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def counts(p,ssa=False):
    text=p.read_bytes()
    pattern=rb' call (dx\.op\.[\w.]+)' if ssa else rb'\bcall [^\n@]*@((?:air|dx\.op|llvm)\.[\w.]+)\('
    return Counter(re.findall(pattern,text))
def ircheck():
    verify()
    records=[];extra=Counter()
    orig={
        'live':lambda h:direct/(h+'.ssa'),
        'dxil':lambda h:file(h,'.dxil.dis'),
        'msc':lambda h:file(h,'-typed.original.ll'),
        'direct':lambda h:direct/(h+'-rt-final.ll')}
    for h,n in eligible().items():
        for stage,ext in zip(orig,['.ssa','.dxil.dis','-typed.original.ll','-rt-final.ll']):
            prior=counts(orig[stage](h),stage=='live')
            op,first=(b'dx.op.waveActiveBit.i32',b'dx.op.waveReadLaneFirst.i32') if stage in ('live','dxil') else (b'air.simd_or.u.i32',b'air.simd_broadcast_first.u.i32')
            for m in modes:
                after=counts(dest/(h+'-'+m+ext),stage=='live')
                assert before_nonzero(prior,op,first)
                drop=prior[op]-after[op],prior[first]-after[first]
                assert drop==(2*n,n),(h,m,stage,n,drop)
                delta=prior.copy();delta.subtract(after)
                del delta[op],delta[first]
                diff={k.decode():v for k,v in delta.items() if v}
                extra.update((stage,m,k) for k in diff)
                records.append([h,m,n,stage,prior[op],prior[first],*drop,json.dumps(diff,sort_keys=True)])
    with (out/'intrinsics.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash mode sites stage or first drop_or drop_first other_old_minus_new'.split());w.writerows(records)
    print('intrinsic rows',len(records),'other changes',extra)
def before_nonzero(c,a,b):return c[a]>0 and c[b]>0
def native():
    def index(p,k):return {z[k]:z for z in read(root/p)}
    manual={z['hash']:z for z in read(root/'rt/raw/mask-native.csv') if z['action']=='lane'}
    direct_base=index('direct/raw/rt/archive.csv','hash')
    records=[]
    for route,suffix in [('msc',''),('direct','-rt')]:
        data=index(out/(route+'-bodies.csv'),'label')
        assert len(data)==len(eligible())*2
        for h,n in eligible().items():
            prev=file(h,'.metallib.archive.bin') if not suffix else direct/(h+suffix+'.metallib.archive.bin')
            expected=rows[h]['nativehash'] if not suffix else direct_base[h]['native']
            assert sha(prev)==expected
            assert rows[h]['geometry']=='32x1x1'
            manual_body=root/'rt/artifacts/mask-panel'/(h+'-lane.metallib.archive.bin')
            assert sha(manual_body)==manual[h]['codehash']
            for m in modes:
                label=h+'-'+m
                z=data[label]
                assert [z[k] for k in ['hash','mode','sites','width','tg']]==[h,m,str(n),'32','0'],z
                lib=dest/(label+suffix+'.metallib')
                main=Path(str(lib)+'.archive.bin')
                assert sha(lib)==z['library'] and sha(main)==z['sha'] and main.stat().st_size==int(z['bytes'])
                old=prev.stat().st_size;new=int(z['bytes'])
                ref=manual[h]['codehash'] if not suffix else ''
                records.append([h,n,route,m,old,new,new-old,z['sha']==expected,ref==z['sha'] if ref else '',z['sha']])
    with (out/'comparison.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash sites route mode base bytes delta same manual native'.split());w.writerows(records)
    for route in ['msc','direct']:
        for m in modes:
            items=[r for r in records if r[2:4]==[route,m]]
            d=sorted(x[6] for x in items)
            print(route,m,'count',len(d),'delta min med max',d[0],d[len(d)//2],d[-1],'same',sum(x[7] for x in items),'manual',sum(bool(x[8]) for x in items),'larger',sum(v>0 for v in d))
if __name__=='__main__':
    for op in sys.argv[1:] or ['ir','native']:
        {'ir':ircheck,'native':native}[op]()
