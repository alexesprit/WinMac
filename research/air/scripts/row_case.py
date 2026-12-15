"""Private controlled edits for 8c99. Retain unnamed values, entry block and ABI."""
from loop_traffic import *
from traversal import Graph,names,label as block_label,defn
out=work/'row';notes=raw/'row'
for d in (out,notes):d.mkdir(exist_ok=True)
sources={'intact':lib(first,'stock','closed'),'probe':product/'stock-closed.metallib'}
def destination(which,variant):
    return out/(which+'-'+variant+'.metallib')
def assemble(text):
    return word(subprocess.check_output([metal(),'-passes=verify','-o','-','-'],input=text.encode()))
def strip(s):return re.sub(r' +; preds = [^\n]+','',s)
def generate(task,which,variants,apply):
    src=sources[which];s=src.with_suffix('.ll').read_text()
    assert typed(unwrap(src.read_bytes()))==s
    md=lambda x:[line for line in x.splitlines() if line.startswith(('define ','!air.'))]
    records=[]
    for tag in variants:
        p=destination(which,tag);ll=p.with_suffix('.ll')
        z=apply(tag)
        if task=='run' and not p.exists():
            bc=assemble(z)
            t=typed(bc)
            assert edges(s)==edges(t) and md(s)==md(t)
            if tag=='control':assert strip(t)==strip(s)
            ll.write_text(t)
            p.write_bytes(pack(src.read_bytes(),bc))
        t=ll.read_text()
        # The Apple bitcode writer serializes use lists differently on a text round trip.
        assert strip(t)==strip(typed(unwrap(p.read_bytes())))
        assert strip(t)==strip(typed(assemble(z)))
        assert edges(s)==edges(t) and md(s)==md(t)
        m=metrics(t)
        records.append([which,tag,sha(src),sha(ll),sha(p),*[m[x] for x in ['br','phi','load','shl','lshr','select','getelementptr']]])
        print(which,tag,*records[-1][5:],flush=True)
    return records
def capture(task,which,variants):
    archive=FunctionType(ac.archive.__code__,dict(vars(ac),logs=notes))
    src=sources[which]
    info=ac.u.info(ac.u.native_path(src).with_suffix('.obj'))
    rec=[]
    for tag in variants:
        p=destination(which,tag)
        row=archive(task,p,['32','1','1'])
        actual=ac.u.info(ac.u.native_path(p).with_suffix('.obj'))
        match=[int(info[k]==actual[k]) for k in ['main','prefix']]
        assert row[1:3]==[32,0]
        rec.append([which,tag,sha(p),*row,*match])
        print(which,tag,*row[4:7],*match,flush=True)
    return rec
def table(task,action,variants,scenario,title):
    data=[]
    for name,src in sources.items():
        if action=='build':
            data+=generate(task,name,variants,scenario(src.with_suffix('.ll').read_text()))
            spec='which variant source text library br phi load shl lshr select gep'
        elif action=='native':
            data+=capture(task,name,variants)
            spec='which variant library archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj same_main same_prefix'
        else:raise ValueError(action)
    save(notes/(title+'-'+action+'.csv'),spec,data,task)
if __name__=='__main__':
    mode,action=sys.argv[1:]
    table(mode,action,['control'],lambda text:lambda _:text,'control')

