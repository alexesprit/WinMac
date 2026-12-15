"""Account for differences left invisible by the LLVM IR printer."""
from corpus_budget import *
reader=Path('/opt/homebrew/opt/llvm/bin/llvm-bcanalyzer')
def sizes(b):
    text=sp.check_output([reader,'-'],input=b).decode()
    blocks={int(k):int(v) for k,v in re.findall(r'Block ID #(\d+)[^\n]*\n[^\n]+\n\s*Total Size: (\d+)b/',text)}
    assert len(blocks)==text.count('Block ID #')
    return Counter(blocks)
def measure(task):
    data=[]
    for r in rows(extra/'cross.csv'):
        h,key=r['hash'],r['mode']
        inp=(root/'air/artifacts/rtcv'/(h+'-early.metallib')) if key=='simple' else candidate(h,'stock','500')
        p=scope/(h+'-stock')/(key+'-cross.metallib')
        a,b=[unwrap(z.read_bytes()) for z in ([p,inp] if key=='simple' else [inp,p])]
        # a is always the text route and b is always the bitcode route.
        x,y=sizes(a),sizes(b)
        d={k:x[k]-y[k] for k in sorted(set(x)|set(y)) if x[k]!=y[k]}
        assert sum(d.values())==8*(len(a)-len(b)),d
        data.append([h,key,len(a),len(b),len(a)-len(b),d.get(18,0)//8,d.get(22,0)//8,d.get(12,0)//8,
                    ','.join(map(str,d)),sha(a),sha(b)])
    write(extra/'blocks.csv','hash mode text_bytes bc_bytes delta use_order md_kind function blocks text bc',data,task)
    for key in ('simple','ssa'):
        q=[r for r in data if r[1]==key]
        print(key,Counter(x[8] for x in q),'median',*[median(x[i] for x in q) for i in (4,5,6,7)])
def encode(task):
    h=resolve;data=[]
    for route in ('text','bc'):
        b=(local/(h+'.ll')).read_bytes() if route=='text' else unwrap(file(h,'baseline').read_bytes())
        for tag in ['simple','ssa']:
            for keep in (0,1):
                flags=['-passes=function(early-cse'+('<memssa>' if tag=='ssa' else '')+')','-preserve-bc-uselistorder='+str(keep)]
                p=scope/(h+'-stock')/(route+'-'+tag+str(keep)+'.bc')
                if task=='run' and not p.exists():
                    p.write_bytes(lp.word(sp.check_output([lp.metal(),*flags,'-o','-','-'],input=b)))
                z=p.read_bytes();x=sizes(z)
                r,=[r for r in rows(extra/'blocks.csv') if (r['hash'],r['mode'])==(h,tag)]
                if keep:assert r[route]==sha(z)
                assert sha(lp.typed(z).encode())==next(row['text'] for row in rows(extra/'cross.csv') if (row['hash'],row['mode'])==(h,tag))
                data.append([h,route,tag,keep,len(z),x[18],x[22],sha(z)])
                print(route,tag,keep,len(z),x[18],x[22],sha(z)[:8])
    write(extra/'toggle.csv','hash route mode keep bytes use_bits md_kind_bits bitcode',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    measure(task);encode(task)
