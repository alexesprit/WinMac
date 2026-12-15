"""Audit saved data by default. Use run only for missing cases after building."""
from column_replay import *
import column_toggle,column_order,column_physical
def suite(mode):
    cases=Path(__file__).with_name('column_cases.txt').read_text().splitlines()
    allrows=[]
    for line in cases:
        tag,h,m,reps,*k=line.split()
        if mode=='run' and not (out/tag).exists():
            execute({x[:4]:x for x in [g,other]}[h],tag,int(m),int(reps),k)
        task='audit' if mode=='audit' or (log/tag/'scores.csv').is_file() else 'run'
        rows=audit(tag,task)
        assert all(q[1].startswith(h) and q[2]==int(m) and q[4]==int(reps) and q[5]==1 for q in rows)
        assert [q[3] for q in rows]==k
        if tag.startswith('axis-'):column_physical.physical(tag)
        if 'toggle' in tag:column_toggle.check(tag)
        if tag.startswith('order'):column_order.check(tag)
        allrows.extend(rows)
    print(len(cases),'panels',len(allrows),'build runs',sum(x[6] for x in allrows),'surfaces',sum(x[4] for x in allrows),'trials')
    write('full.csv','tag hash mode build trials clock equal us paired_pct size same_route main',allrows,mode)
if __name__=='__main__':suite(sys.argv[1] if len(sys.argv)>1 else 'audit')
