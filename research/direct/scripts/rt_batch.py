"""Build or archive full retained SSA programs. No dispatch for these files."""
from rt_graph import *
import traceback
first=['776d835da5ffa646','87df99711607dd60','9a6eb0b35e956927','0ae69044bfd15035','d5131e7000dad14f','3a6594961b9247e7']
def table(name):
    return {x['hash']:x for x in csv.DictReader((r/name).open())}
def sigs(b):
    sig=set(re.findall(r'^declare .*@air[.].*?\)(?= (?:local_|#)|$)',b,re.M))
    assert len(sig)==b.count('declare ')-sum(line.startswith('declare ') and '@air.' not in line for line in b.splitlines())
    return sig
def profile(h):
    src=file(h,'-typed.original.ll').read_text()
    dst=(a/(h+'-rt-final.ll')).read_text()
    orig=sigs(src);new=sigs(dst)
    return [len(orig),len(new),len(orig-new),len(new-orig)]
def generate_all():
    from rt_air import generate
    old=table('build.csv') if (r/'build.csv').exists() else {}
    graphs=table('graphs.csv')
    with (r/'build.csv').open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow('hash family layout nbytes orig target removed added lib ll'.split())
        for i,(h,q) in enumerate(rows.items()):
            if h in old:continue
            try:
                assert graphs[h]['root_match']==graphs[h]['dxops_match']=='True' and sha(a/(h+'.ssa'))==graphs[h]['ssa']
                lib=a/(h+'-rt.metallib')
                if not lib.is_file():generate(h)
                counts=profile(h)
                w.writerow([h,q['family'],q['geometry'],lib.stat().st_size,*counts,sha(lib),sha(a/(h+'-rt-final.ll'))])
            except Exception:
                with (r/(h+'.failed.log')).open('w') as f:traceback.print_exc(file=f)
                print('failed',h,flush=True)
def archive():
    old=table('archive.csv') if (r/'archive.csv').exists() else {}
    with (r/'archive.csv').open('a',buffering=1) as out:
        w=csv.writer(out)
        if not out.tell():w.writerow('hash family lib width tg nbytes native'.split())
        for i,(h,q) in enumerate(table('build.csv').items()):
            if h in old:continue
            lib=a/(h+'-rt.metallib')
            assert sha(lib)==q['lib']
            arch=Path(str(lib)+'.archive')
            report=r/(h+'.pso')
            if h in first and not report.is_file() and arch.is_file():
                group='first-'+q['family'].lower()+'.pso'
                order=[k for k in first if rows[k]['family']==q['family']]
                lines=(r/group).read_text().splitlines();assert len(lines)==len(order)
                report.write_text(lines[order.index(h)]+'\n')
            if not report.exists() or not arch.exists():
                cmd=[root/'msc/artifacts/archive-panel',*q['layout'].split('x'),lib]
                p=sp.run(cmd,capture_output=True,text=True,timeout=100)
                if p.returncode:
                    (r/(h+'.pso-failed.log')).write_text(p.stdout+p.stderr)
                    print('failed',h,p.returncode,flush=True);continue
                report.write_text(p.stdout)
            width,tg=report.read_text().strip().split(',')
            with (r/(h+'.extract.log')).open('w') as log:
                sp.run([root/'agx/scripts/extract',arch],check=True,stdout=log,stderr=log)
            main=Path(str(arch)+'.bin')
            w.writerow([h,q['family'],q['lib'],width,tg,main.stat().st_size,sha(main)])
            if i%10==0:print('archived',i+1,h,flush=True)
def review():
    build=table('build.csv')
    print('built',len(build),'of',len(rows))
    diff=[h for h,x in build.items() if x['removed']!='0' or x['added']!='0']
    print('signature variations',len(diff),diff[:6])
    if (r/'archive.csv').exists():
        report=table('archive.csv')
        print('archived',len(report),'widths',collections.Counter(x['width'] for x in report.values()))
if __name__=='__main__':
    for op in sys.argv[1:]:
        {'build':generate_all,'archive':archive,'review':review}[op]()
