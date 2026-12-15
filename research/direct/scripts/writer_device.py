"""Join the 258 identical ABI outputs by hash, capture four new ones and text controls."""
from writer_suite import *
from statistics import median
def join(task):
    unchanged=u.rows(raw/'formal-native-131.csv')
    existing={(x['hash'],x['route']):x for x in unchanged}
    assert len(existing)==len(unchanged)==258
    data=[]
    for q,s in selected(131):
        h=q['hash']
        good=trycase('audit',h,s,'abi')
        assert good[3]
        if (h,s) in existing:
            rec=existing[h,s]
            assert good[-2]==rec['library']==sha(dest(h,s)/'output.metallib')
            data.append(list(rec.values()))
        else:
            row=capture(task,q,s,'abi')
            assert row and row[7]==good[-2]
            data.append(row)
    assert len(data)==262
    target=raw/'abi-native-131.csv'
    u.save(target,' '.join(unchanged[0]),data,task)
    samples=u.rows(target)
    for family in ('Resolve','Gather'):
        for s in ('msc','direct'):
            group=[x for x in samples if x['family']==family and x['route']==s]
            def col(key):return [int(x[key]) for x in group]
            print(family,s,len(group),'same',[sum(col(k)) for k in ('same_main','same_prefix','same_metadata','same_obj')])
            for k in ('delta_bytes','delta_f0','delta_f14'):
                v=col(k)
                print(k,min(v),median(v),max(v),'decrease/increase',sum(x<0 for x in v),sum(x>0 for x in v))
def fresh(task):
    records=json.loads((raw/'from-ssa.json').read_text())
    legacy={k:d for k,_,d in json.loads((raw/'legacy.json').read_text())}
    data=[]
    for row in records:
        key=row['key']
        for old in (False,True):
            label=key+('-old' if old else '')
            lib=out/'from-ssa'/(label+'.metallib')
            assert sha(lib)==(legacy[key] if old else row['output'])
            a=Path(str(lib)+'.archive')
            stamp=raw/('from-'+label+'.limits')
            if task=='run' and not stamp.exists():
                z=subprocess.check_output([lab/'msc/artifacts/archive-panel',*row['threadgroup'].split()[1:4],lib],text=True)
                subprocess.run([lab/'agx/scripts/extract',a],stdout=subprocess.DEVNULL,check=True)
                stamp.write_text(z)
            simd,tg=map(int,stamp.read_text().strip().split(','))
            assert simd==32
            native=u.identify(lib)
            rec=u.info(u.native_path(lib).with_suffix('.obj'))
            data.append([key,14 if old else 23,simd,tg,sha(lib),sha(a),*native,
                         len(rec['prefix']),hashlib.sha256(rec['prefix']).hexdigest(),len(rec['relocs'])])
            print(key,14 if old else 23,simd,tg,*native[1:],flush=True)
    u.save(raw/'fresh-native.csv','program llvm simd tg library archive main bytes f0 f14 prefix_bytes prefix relocs',data,task)
if __name__=='__main__':
    task,*actions=sys.argv[1:]
    for action in actions:{'join':join,'fresh':fresh}[action](task)
