import statistics as st,csv,sys,collections
x=collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1])):x[int(r['case']),int(r['scattered']),int(r['mode'])].append(float(r['us']))
print('case,scattered,union,uniform,lane,ratio,short,mixed')
for i in range(9):
    for j in range(2):
        vals=[x[i,j,k] for k in [1,2,3,6,7,8]]
        assert all(len(v)==12 and min(v)>0 for v in vals)
        print(i,j,*[round(st.median(v),2) for v in vals],sep=',')
