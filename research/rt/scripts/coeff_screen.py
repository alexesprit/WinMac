"""Record candidate frequency separately from conditional transform eligibility."""
from coeff_pass import *
def write(mode,name,fields,data):
    p=results/name;items=[fields.split()]+[list(map(str,q)) for q in data]
    if mode=='run':
        with p.open('w') as f:csv.writer(f).writerows(items)
    assert list(csv.reader(p.open()))==items
def screen(mode,extended=False):
    sites=list(csv.DictReader((results/'sites.csv').open()))
    census=list(csv.DictReader((r/'series.csv').open()))
    combos=defaultdict(lambda:defaultdict(list))
    for q in sites:combos[q['program']][q['stage']].append(q['first'])
    assert all(set(v)=={'ssa','dxil','msc','direct'} and len(set(map(tuple,v.values())))==1 for v in combos.values())
    peaks={(z['key'],z['stage']):z['block'] for z in csv.DictReader((root/'msc/raw/lifetime/peaks-all.csv').open())}
    data=[];c=Counter()
    for q in census:
        h=q['hash']
        if h not in combos:continue
        for stage in ['msc','direct']:
            text=paths(h)[stage].read_text();g=graph(text)
            for site in candidates(stage,text):
                b,iv,first,ld,s=site
                ty='';hoist=0
                try:
                    m=Plan(g,site,extended)
                    m.apply(text,'middle')
                    verdict='conditional'
                    ty=m.ty;hoist=int(bool(m.addr))
                except Refusal as e:verdict=str(e)
                peak=int(peaks[h,stage]==b)
                data.append([h,stage,b,iv,first,ld,ty,hoist,peak,verdict])
                c[stage,verdict]+=1
    write(mode,'eligible-eq.csv' if extended else 'eligible.csv','program stage block index start loads carry can_hoist at_peak verdict',data)
    print(len(combos),round(sum(float(q['profile_ms']) for q in census if q['hash'] in combos),4),sum(z[-2] for z in data),c)
if __name__=='__main__':screen(sys.argv[1],'eq' in sys.argv)
