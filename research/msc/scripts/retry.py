"""Retry only the inputs whose debug compiler exceeded the first budget."""
from recover import run, here, csv
import subprocess
r=here/'raw'
file=r/'retry.csv'
done={row[0] for row in csv.reader(file.open())} if file.exists() else set()
with file.open('a') as f:
    w=csv.writer(f)
    for h,t,status,*_ in list(csv.reader((r/'coverage.csv').open()))[1:]:
        if status!='timeout' or h in done:continue
        try:counts,n,idx=run(h,150)
        except subprocess.TimeoutExpired:
            print(h,'timeout');continue
        w.writerow([h,t,'ok',*counts,n,' '.join(map(str,idx))]);f.flush()
        print(h,n,idx,counts)
