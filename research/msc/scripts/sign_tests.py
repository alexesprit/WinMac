"""Inject ephemeral SSA violations in a second compiler. Serialize only the restored graph."""
from sign_matrix import *
from types import FunctionType
mutant=art/'check-compiler'
exe=mutant/'target/release/examples/vote_emit'
def build(task,label):
    if task=='run' and not mutant.exists():shutil.copytree(tree,mutant,ignore=shutil.ignore_patterns('target'))
    source=mutant/pb.relative/'bitcode/study_views.rs'
    check=source.with_name('view_shape_tests.inc')
    base=(src/'study_views.rs').read_text()
    marker='        let origins = sites.iter()'
    assert base.count(marker)==1
    edited=base.replace(marker,'        self.view_shape_checks(ud_bytes, &plan, &sites);\n'+marker)+'\ninclude!("view_shape_tests.inc");\n'
    for p,data in [(source,edited.encode()),(check,(src/check.name).read_bytes())]:
        if task=='run' and (not p.exists()or p.read_bytes()!=data):p.write_bytes(data)
        assert p.read_bytes()==data
    if task=='run':
        with (logs/('test-compiler-'+label+'.log')).open('x') as f:
            sp.run(['cargo','build','--offline','--release','-p','winmac-shader','--example','vote_emit'],cwd=mutant,
                    check=True,stdout=f,stderr=f)
    write(logs/('negative-compiler-'+label+'.csv'),'source mutations binary',[[sha(source),sha(check),sha(exe)]],task)
def test(task,subset):
    fn=FunctionType(emit.__code__,dict(globals(),tree=mutant,compiler=exe),argdefs=emit.__defaults__)
    data=[]
    for h in target_set(subset):
        p,t,hits,summary,same=fn(task,h,'inspect',tag='mutants')
        n,=re.findall(r'^view mutation checks (\d+) joins (\d+)$',t,re.M)
        count,joins=map(int,n)
        assert count==len(hits)*25+joins*2,(count,len(hits),joins)
        assert Counter((k,x,y) for _,k,x,y in hits)==expected(h,'both')
        assert same and 'view changed' not in t
        data.append([h,len(hits),joins,count,sha(p),sha(p.with_suffix('.ssa'))])
    if subset in ('pilot','panel'):assert sum(row[2] for row in data)>0
    write(logs/('mutants-'+subset+'.csv'),'hash sites joins controls dxil ssa',data,task)
    print(subset,'sites joins controls',*[sum(row[j]for row in data)for j in (1,2,3)])
if __name__=='__main__':
    task,action,key=sys.argv[1:];assert task in ('run','audit')and action in ('build','test')
    (build if action=='build'else test)(task,key)
