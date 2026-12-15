"""Measure the isolated pass on the same 429 Wave32 candidates as first-strict."""
from inner import *
from collections import Counter
work=tree/'panel'
def emit():
    work.mkdir(exist_ok=True)
    with (raw/'inner-scan.csv').open('w',buffering=1) as log:
        w=csv.writer(log)
        w.writerow('hash touch hot before after changed accepted escaped other'.split())
        for row in csv.DictReader((raw/'first-strict.csv').open()):
            h=row['hash']
            orig=src/(h+'.dxil')
            dst=work/(h+'-inner.dxil')
            proc=sp.run([tree/'target/release/examples/vote_emit',data/(h+'.cdxil'),dst],env=dict(os.environ,STUDY_INNER='1'),stderr=sp.PIPE,check=True,text=True)
            (work/(h+'.log')).write_text(proc.stderr)
            accept=proc.stderr.count('inner accepted')
            changed=orig.read_bytes()!=dst.read_bytes()
            if changed:shutil.copyfile(orig,work/(h+'-base.dxil'))
            assert changed==bool(accept),(h,accept,proc.stderr[:180])
            escaped=proc.stderr.count('skip escape')
            w.writerow([h,row['touch'],row['hot'],orig.stat().st_size,dst.stat().st_size,int(changed),accept,escaped,len(proc.stderr.splitlines())-accept-escaped])
def summary():
    rows=list(csv.DictReader((raw/'inner-scan.csv').open()))
    print(len(rows),'changed',sum(int(x['changed']) for x in rows),Counter((r['accepted'],r['escaped'],r['other']) for r in rows))
def convert():
    paths=[p.stem for p in sorted(work.glob('*.dxil')) if (work/(p.stem.split('-')[0]+'-base.dxil')).exists()]
    assert paths
    sp.run([sys.executable,root/'msc/scripts/convert.py','--inner',*paths],check=True)
if __name__=='__main__':
    for cmd in sys.argv[1:]:dict(emit=emit,summary=summary,convert=convert)[cmd]()
