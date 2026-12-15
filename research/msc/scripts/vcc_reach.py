from halves import *
import csv,shutil,collections
r=root/'msc/raw'
if '--build' in sys.argv:
    shutil.copyfile(root/'msc/src/vcc_reach.rs',tree/'crates/winmac-shader/examples/vcc_reach.rs')
    env=dict(os.environ);env.pop('STUDY_VOTES',None)
    with (r/'vcc-reach.csv').open('w') as out,(r/'vcc-diag.log').open('w') as log:
        sp.run(['cargo','run','--offline','-q','--release','-p','winmac-shader','--example','vcc_reach','--',Path.home()/'WinMac/reports/compiler-next',r/'joined.csv'],cwd=tree,stdout=out,stderr=log,check=True,env=env)
items=list(csv.DictReader((r/'vcc-reach.csv').open()))
for active in (False,True):
    a=[x for x in items if not active or float(x['touch'])>0]
    def count(key):return collections.Counter(x[key] for x in a).most_common(6)
    print('active',active,'programs',len(set(x['hash'] for x in a)),'sites',len(a))
    print(*(count(key) for key in ['width','exec','form','producer','then_first']),sep='\n')
    print('width/form counts',collections.Counter((x['width'],x['form']) for x in a))
    sample=[x for x in a if x['form']=='form=form' and x['producer'].startswith('v_cmp') and x['skip']=='true' and x['writes_exec']=='false']
    print('compare, simple skip with no EXEC update, ordinary',len(sample),collections.Counter(x['hash'] for x in sample).most_common(8))
