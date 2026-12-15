"""Apply graph recognition directly to original libraries. Pipeline only."""
from stock_demand import *
import csv,subprocess as sp
r=Path(__file__).resolve().parents[2]
a=r/'msc/artifacts'
d=r/'air/artifacts/stock-panel'
d.mkdir(exist_ok=True)
def rows(p):return list(csv.DictReader(p.read_text().splitlines()))
def pairs():
    initial={x['shader']:x for x in rows(r/'msc/raw/panel.csv') if x['variant']=='a'}
    for row in rows(r/'air/raw/stock-census.csv'):
        if not int(row['raw_graph']):continue
        h=row['hash']
        if h in initial:
            x=initial[h]
            yield h,'base',a/'panel'/(h+'-a'),x['xyz'],x['main_B']
        else:
            x=next(x for x in rows(r/'msc/raw/inner-panel.csv') if x['hash']==h and x['variant']=='base')
            yield h,'base',a/'inner/panel'/(h+'-base'),'32x1x1',x['main_B']
            y=next(x for x in rows(r/'msc/raw/inner-final.csv') if x['hash']==h)
            yield h,'guarded',a/'inner/guard'/(h+'-branch'),'32x1x1',y['main_B']
def build():
    for h,mode,src,shape,prev in pairs():
        run(str(src),str(d/(h+'-'+mode)),'integer')
def archive():
    with (r/'air/raw/stock-panel.csv').open('w',buffering=1) as log:
        w=csv.writer(log)
        w.writerow('hash mode sites removed threads before_B after_B tg_B input_mtlb_B output_mtlb_B'.split())
        for h,mode,src,shape,prev in pairs():
            stem=h+'-'+mode
            lib=d/(stem+'.metallib')
            cfg=json.loads((d/(stem+'.decisions.json')).read_text())
            width,tg=sp.check_output([a/'archive-panel',*shape.split('x'),lib],text=True).strip().split(',')
            assert width=='32'
            arc=Path(str(lib)+'.archive')
            sp.run([r/'agx/scripts/extract',arc],stdout=sp.DEVNULL,check=True)
            w.writerow([h,mode,len(cfg),sum(x['replace'] for x in cfg),shape,prev,Path(str(arc)+'.bin').stat().st_size,tg,src.with_suffix('.metallib').stat().st_size,lib.stat().st_size])
if __name__=='__main__':dict(build=build,archive=archive)[sys.argv[1]]()
