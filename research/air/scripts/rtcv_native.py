"""Native effect of basic block widening reuse. Compare against the same printer round trip."""
from rtcv import *
sys.path.insert(0,str(root/'agx/scripts'))
from cv_view import view
from distance import offsets
def path(h,m):
    return a/(h+'-'+m+'.metallib')
def build():
    table=lookup()
    for i,(h,q) in enumerate(table.items()):
        if q['family']!='Resolve':continue
        assert sha(path(h,'early'))==q['early_lib']
        if all(path(h,m).exists() for m in ('copy','same')):continue
        text=file(h,'-typed.original.ll').read_text()
        b=file(h,'.metallib').read_bytes()
        for mode,source in [('copy',text),('same',merge(text)[0])]:
            lib,code=optimize(b,'verify',source)
            assert count(code)==int(q['same' if mode=='same' else 'msc'])
            assert other(code)==other(text)
            path(h,mode).with_suffix('.ll').write_text(code)
            path(h,mode).write_bytes(lib)
        if i%20==0:print('build',i,h,flush=True)
def archive():
    for h,q in lookup().items():
        if q['family']!='Resolve':continue
        for mode in ['copy','same','early']:
            lib=path(h,mode)
            if not lib.is_file():continue
            log=r/(lib.stem+'.pso')
            ar=Path(str(lib)+'.archive')
            if not ar.exists() or not log.exists():
                p=sp.run([root/'msc/artifacts/archive-panel',*rows[h]['geometry'].split('x'),lib],capture_output=True,text=True,timeout=180)
                if p.returncode:
                    print(h,mode,p.returncode,p.stderr[-200:],flush=True);continue
                log.write_text(p.stdout.strip()+' '+sha(lib)+' '+sha(ar)+'\n')
            assert log.read_text().split()==['32,0',sha(lib),sha(ar)]
            if not Path(str(ar)+'.bin').exists():
                with (r/(lib.stem+'.extract')).open('w') as f:sp.run([root/'agx/scripts/extract',ar],check=True,stdout=f,stderr=f)
        if len(list(r.glob('*.pso')))%30==0:print(len(list(r.glob('*.pso'))),'PSOs so far',flush=True)
def audit():
    table=lookup()
    with (r/'native.csv').open('w',buffering=1) as out:
        w=csv.writer(out)
        w.writerow('hash mode calls loads bytes edges matches lib native'.split())
        for h,q in table.items():
            if q['family']!='Resolve':continue
            for m in ['orig','copy','same','early','direct']:
                if m in ['orig','direct']:
                    lib=file(h,'.metallib') if m=='orig' else direct/(h+'-rt.metallib')
                    ll=file(h,'-typed.original.ll') if m=='orig' else direct/(h+'-rt-final.ll')
                else:
                    lib=path(h,m);ll=lib.with_suffix('.ll')
                    ar=Path(str(lib)+'.archive')
                    assert (r/(lib.stem+'.pso')).read_text().split()==['32,0',sha(lib),sha(ar)]
                text=ll.read_text();main=Path(str(lib)+'.archive.bin');buf=main.read_bytes()
                if m=='orig':
                    assert sha(main)==rows[h]['nativehash'] and sha(lib)==rows[h]['libhash']
                    baseline=text
                if m=='same':
                    edit,n,folds,_=merge(baseline)
                    assert n==int(q['recognized']) and folds==count(baseline)-count(text)
                if m=='early':assert sha(lib)==q['early_lib'] and sha(ll)==q['early_ir']
                assert count(text)==int(q[{'copy':'msc','orig':'msc','direct':'clean'}.get(m,m)])
                edges=list(offsets(buf))
                assert all(0<=t<len(buf) for pc,t in edges)
                w.writerow([h,m,count(text),text.count(' = load '),len(buf),len(edges),len(view(buf)),sha(lib),sha(main)])
def summarize():
    tbl=collections.defaultdict(dict)
    for x in csv.DictReader((r/'native.csv').open()):tbl[x['mode']][x['hash']]=x
    for name,group in tbl.items():
        ref=tbl['orig' if name in ['copy','orig','direct'] else 'copy']
        delta=[int(q['bytes'])-int(ref[h]['bytes']) for h,q in group.items()]
        print(name,len(group),'identical',sum(q['native']==ref[h]['native'] for h,q in group.items()),'smaller',sum(x<0 for x in delta),'net',sum(delta),'range',min(delta),max(delta),'edge deltas',sum(q['edges']!=ref[h]['edges'] for h,q in group.items()),'narrow probe hits',sum(int(q['matches']) for q in group.values()))
if __name__=='__main__':
    for n in sys.argv[1:]:{'build':build,'archive':archive,'audit':audit,'summary':summarize}[n]()
