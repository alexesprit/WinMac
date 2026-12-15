"""Test whether the six extra EarlyCSE folds depend on Apple MemorySSA's cap."""
from corpus_roots import *
special=['20b78ee12ecdb57d','f133e35efed2a48a']
def sanitize(t):
    body=t[t.index('define '):t.index('\n}')]
    return re.sub(r', !invariant.load !\d+','',body)
def window(task):
    data=[]
    for h in special:
        t,q=[file(h,tag).with_suffix('.ll').read_text() for tag in ['early','combined']]
        lines=t.splitlines()
        reloaded=Counter()
        defs=defaultdict(list)
        for i,line in enumerate(lines):
            if ' = load ' not in line:continue
            v,vol,tp,space,kind,addr=unpack(line)
            if space!=2 or kind!='ptr' or vol:continue
            key=tp,addr
            if defs[key] and v+' = load ' not in q:
                j,prev=defs[key][-1]
                section='\n'.join(lines[j:i])
                a=section.count('call void @air.wg.barrier(')
                assert prev+' = load ' in q
                uses=sum(v+',' in x and '@air.sample' in x for x in lines)
                before=sum(prev+',' in x and '@air.sample' in x for x in lines)
                after=sum(prev+',' in x and '@air.sample' in x for x in q.splitlines())
                assert uses>0 and after==uses+before
                data.append([h,v,prev,tp,addr,j+1,i+1,a,section.count(' = load '),uses,before,after])
            defs[key].append((i,v))
    assert len(data)==6
    write(reports/'correlated.csv','hash removed old type addr first second barriers loads removed_uses prior_uses merged_uses',data,task)
def limits(task):
    data=[]
    for h in special+[other,hair]:
        t=(local/(h+'.ll')).read_text()
        refs=[sanitize(file(h,tag).with_suffix('.ll').read_text()) for tag in ('early','combined')]
        for value in [0,1,128,500,65536]:
            p=work/h/f'cap-{value}.ll'
            if task=='run' and not p.exists():
                r=sp.check_output([lp.metal(),'-earlycse-mssa-optimization-cap='+str(value),
                                  '-passes=function(early-cse<memssa>)','-o','-','-'],input=t.encode())
                p.write_text(lp.typed(lp.word(r)))
            x=p.read_text()
            z=sanitize(x)
            cnt=Counter()
            for l in x.splitlines():
                if ' = load ' not in l:continue
                _,_,_,space,kind,_=unpack(l)
                cnt[space]+=1
                if kind=='ptr' and space==2:cnt['ptr']+=1
            data.append([h,value,sha(p),cnt[1],cnt[2],cnt['ptr'],int(z==refs[0]),int(z==refs[1])])
            print(h,value,*data[-1][3:],flush=True)
    write(reports/'caps.csv','hash cap text device constant pointers early combined',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    window(task);limits(task)
