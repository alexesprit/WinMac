"""Do the DXIL hints change precisely the same downstream bodies as the AIR edits?"""
from loop_check import *
sys.path.insert(0,str(root/'air/scripts'))
import volume_family as v
def stage(h,k):
    variant={'msc':'00','msc-vol10':'10','msc-vol01':'01','msc-vol11':'11'}[k]
    ll=(d/(h+'-'+variant+'-typed.original.ll')).read_text()
    expected=v.annotate(file(h,'-typed.original.ll').read_text(),[int(x) for x in variant])
    def clean(text):
        # Shared property nodes are interned in the DXIL route.
        for value in re.findall(r', !llvm.loop (!\d+)',text):
            n,=re.findall('^'+value+r' = distinct !\{'+value+r', (!\d+)\}$',text,re.M)
            assert n+' = !{!"llvm.loop.unroll.disable"}\n' in text
        return re.sub(r', !llvm.loop !\d+',', !llvm.loop !checked',text.split('\n!')[0])
    assert clean(ll)==clean(expected)
    if variant=='00':
        assert ll==expected
    else:
        prop,=re.findall(r'^(!\d+) = !\{!"llvm\.loop\.unroll\.disable"\}$',ll,re.M)
        simple=ll.replace(prop+' = !{!"llvm.loop.unroll.disable"}\n','')
        for mark in re.findall(r', !llvm.loop (!\d+)',ll):
            simple=simple.replace(', !llvm.loop '+mark+'\n','\n')
            simple=simple.replace(mark+' = distinct !{'+mark+', '+prop+'}\n','')
        assert simple==file(h,'-typed.original.ll').read_text()
    assert ll.count('!llvm.loop')==variant.count('1')
    return d/f'{h}-{variant}.metallib'
def setup():
    verify_dx('audit');report('audit')
    assert (v.d/'hint.mm').read_text()==v.driver()
    for priv in (0,1):
        name='hint'+str(priv)
        if not (d/name).exists():shutil.copy2(v.d/name,d/name)
        assert sha(d/name)==sha(v.d/name)
    for h in family:
        for k in v.builds('msc')[:-1]:stage(h,k)
def play(mode):
    setup()
    compare=v.adapted(v.compare,d=d,r=r)
    data=[];native=[]
    for h,case,mask,priv in v.f.panels():
        if mask!=int(bool(v.f.model.layout(h)[1])):continue
        kinds=v.builds('msc')[:-1]
        rows=compare(h,case,mask,priv,'msc',1,1,'msc',mode,title='hint',kinds=kinds,stage=stage,rounds=8,host='hint')
        saved=v.d/f'grid-{h[:4]}-msc-short-{mask}-{priv}-0-1-msc'
        for row in rows:
            tag,k=row[0],row[9]
            def p(folder,suffix):return folder/(k+'.metallib'+suffix)
            old=p(saved,'.archive.bin')
            new=p(d/tag,'.archive.bin')
            assert new.read_bytes()==old.read_bytes()
            native.append([h,k,row[10],row[-3],row[-2],sha(new),sha(p(saved,'')),sha(p(d/tag,''))])
        data.extend(rows)
    store_table(r/'play.csv',v.cols,data,mode)
    store_table(r/'bodies.csv','hash build exact sites bytes native air_lib dxil_lib',native,mode)
    assert len(native)==28
    print(len(native),'bodies match. Equal libraries',sum(x[-1]==x[-2] for x in native))
if __name__=='__main__':
    if sys.argv[1]=='setup':setup()
    else:play(sys.argv[1])
