import csv,sys,statistics as s,collections
for path in sys.argv[1:]:
    groups=collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        assert int(r['errors'])==0 and float(r['us'])>0
        if int(r['trial'])>=2:groups[r['path']].append(float(r['us']))
    for k,x in groups.items():print(path,k,len(x),round(s.median(x),3),[round(t,3) for t in s.quantiles(x,n=4)])
