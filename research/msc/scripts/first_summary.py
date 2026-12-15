"""Join final-module site counts to the captured hot families."""
from first_survival import root,raw,csv
hot={r['hash']:r for r in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
def read(label):
    return {r['hash']:r for r in csv.DictReader((raw/(label+'.csv')).open())}
base=read('first-live')
compare=read('first-strict')
for label,d in [('baseline',base),('strict',compare)]:
    print(label,'total',len(d))
    for key,rule in [('overall',lambda h,x:True),('active',lambda h,x:float(x['touch'])>0),('hot',lambda h,x:h in hot),('Resolve',lambda h,x:h in hot and 'Resolve' in hot[h]['name']),('Gather',lambda h,x:h in hot and 'Gather' in hot[h]['name'])]:
        sub=[x for h,x in d.items() if rule(h,x)]
        print(key,len(sub),'sites/programs',*(k+'='+str(sum(int(x[k]) for x in sub))+'/'+str(sum(int(x[k])>0 for x in sub)) for k in list(next(iter(d.values())))[3:-1]))
    for h,x in d.items():
        if h in hot and int(x['guard_or_outside']):print(h,hot[h]['name'],hot[h]['ms/frame'],x['guard_or_outside'],x['touch'])
assert all(base[h]['bytes']==x['bytes'] for h,x in compare.items())
print('changed strict',sum(x!=base[h] for h,x in compare.items()))
files=[h for h in compare if (root/'msc/artifacts/first-live'/(h+'.dxil')).exists()]
assert all((root/'msc/artifacts/first-live'/(h+'.dxil')).read_bytes()==(root/'msc/artifacts/first-strict'/(h+'.dxil')).read_bytes() for h in files)
print('binary compared',len(files))
