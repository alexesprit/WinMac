"""Inspect dynamic descriptor dependency paths and active CPU values."""
from deep_code import *
def sources(p,label,keys,limit=60):
    log=(raw/label/'cpu.log').read_text().splitlines()
    values={}
    entries={}
    for line in log:
        if line.startswith('v'):values[line.split()[0]]=' '.join(line.split()[1:])
        if line.startswith('read '):entries[line.split()[1]]=' '.join(line.split()[3:])
    queue=list(map(lambda k:'v'+str(k),keys));seen=set()
    while queue and len(seen)<limit:
        name=queue.pop(0)
        if name in seen or name[0]!='v':continue
        seen.add(name)
        ty,what,*args=p.d[name]
        if name not in entries:
            if what=='phi' and values:
                hits=[x for x in args[::2] if x.startswith('c') or x in values]
                queue+=hits
            elif what!='call' or not ('Load' in args[0] or 'sample' in args[0]):queue+=args
        if name in entries or what in ('call','phi') or name in ['v'+str(k) for k in keys]:
            print(name,p.at[name],what,*args[:7],values.get(name,''),entries.get(name,''))
if __name__=='__main__':sources(Resolve(focus),sys.argv[1],sys.argv[2:])
