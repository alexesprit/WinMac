"""List shortest CFG detours from a checked trajectory to paired OR sites."""
from deep_report import *
def branches(p,label):
    active={'b'+row['block'] for row in csv.DictReader((raw/label/'cpu.csv').open()) if int(row['hits'])}
    prev=defaultdict(list)
    for k,line in p.br.items():
        for t in line[1:]:
            if t[0]=='b':prev[t].append(k)
    for name,line in p.d.items():
        if 'dx.op.waveActiveBit.i32' not in line:continue
        block=p.at[name]
        seen={};queue=[[block]];hops=[]
        while queue:
            path=queue.pop(0);end=path[0]
            if end in seen:continue
            seen[end]=len(path)
            if end in active:hops.append(path)
            else:queue.extend([[b]+path for b in prev[end]])
        yield name,block,hops
if __name__=='__main__':
    p=Resolve(focus)
    for i,(k,b,paths) in enumerate(branches(p,sys.argv[1])):
        if i%2==1:continue
        print(k,b,*[(len(t)-1,t[0],p.br[t[0]][1:2],t[1:4]) for t in paths[:4]])
