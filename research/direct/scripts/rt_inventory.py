"""Find selection obligations across all graph shapes, including dimension uses."""
from rt_graph import *
C=collections.Counter
def analyze(h):
    code=(a/(h+'.ssa')).read_text()
    definitions={k:n for k,n in re.findall(r'^(c[0-9]+) i[0-9]+ int (-?[0-9]+)$',code,re.M)}
    out=C()
    mode=rows[h]['family']
    def report(name,*fields):
        out[mode,name,' '.join(str(f) for f in fields)]+=1
    def arg(k):
        if k in definitions:return definitions[k]
        return '*'
    def depth(k):
        val=arg(k)
        return val.split(',')[0] if ',' in val else val
    for line in code.splitlines():
        row=line.split()
        if len(row)<3:continue
        k,t,op,*fields=row
        if k.startswith('g'):report('global',op,t)
        if k.startswith('c'):
            if op=='int':definitions[k]=fields[0]
            elif op=='float':definitions[k]='f'+fields[0]
            elif op=='record':definitions[k]=','.join(map(arg,fields))
            elif op=='undef':definitions[k]='_'
        if not k.startswith('v'):continue
        if op=='extract' and fields[0] in definitions:report('dim.field',arg(fields[0]),fields[1])
        if op=='call':
            fn,opcode,*params=fields;name=fn[6:]
            if name=='annotateHandle':definitions[k]=arg(params[-1])
            if name=='getDimensions':definitions[k]='dim'+arg(params[0])
            typ=arg(opcode)
            if name.startswith('sample') or name.startswith('textureGather'):
                p=[depth(x) for x in params[:2]]+['v' if arg(x)!='_' else '_' for x in params[2:6]]+[arg(x) for x in params[6:]]
            elif name.startswith('textureLoad'):p=[depth(params[0]),arg(params[1]),arg(params[4]),*map(arg,params[5:])]
            elif name.startswith(('rawBuffer','buffer','textureStore')):p=[depth(params[0]),*map(arg,params[-2:] if name.startswith('raw') else params[-1:])]
            elif name.startswith(('unary','binary','tertiary')):p=[]
            elif name=='annotateHandle':p=[arg(params[-1])]
            elif name=='cbufferLoadLegacy.i32':p=[arg(params[0])]
            else:p=list(map(arg,params))
            report(name,typ,*p)
        elif op in ('bin','cast'):report('op',op,t,fields[0])
    return out
def save(keys):
    stats=C();coverage=C();first={}
    for h in keys:
        x=analyze(h)
        stats.update(x);coverage.update(x.keys())
        for k in x:first.setdefault(k,h)
    with (r/'ops.csv').open('w') as dest:
        w=csv.writer(dest);w.writerow('group op shape calls graphs example'.split())
        for k in sorted(stats):w.writerow([*k,stats[k],coverage[k],first[k]])
    for fam in ['Gather','Resolve']:
        print(fam)
        for op in sorted(set(k[1] for k in stats if k[0]==fam)):
            seq=[k[2] for k in stats if k[:2]==(fam,op)]
            print(op,len(seq),' / '.join(sorted(seq))[:164])
if __name__=='__main__':save(list(rows)[:6] if 'first' in sys.argv else rows)
