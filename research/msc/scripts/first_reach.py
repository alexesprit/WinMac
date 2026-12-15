from crosslane import *
import shutil
r=root/'msc/raw'
if '--build' in sys.argv:
    shutil.copyfile(root/'msc/src/first_reach.rs',tree/'crates/winmac-shader/examples/first_reach.rs')
    with (r/'first-reach.csv').open('w') as log:
        sp.run(['cargo','run','--offline','-q','--release','-p','winmac-shader','--example','first_reach','--',Path.home()/'WinMac/reports/compiler-next'],cwd=tree,stdout=log,check=True)
rows=list(csv.DictReader((r/'first-reach.csv').open()))
print('width active programs withFirst vector waterfalls full narrowed guarded conditional unknown affected_programs')
for width in ('32','64'):
    for active in (False,True):
        items=[x for x in rows if x['width']==width and (not active or float(x['touch'])>0)]
        print(width,active,len(items),sum(int(x['first'])>0 for x in items),*(sum(int(x[k]) for x in items) for k in ('vector','waterfall','full','narrow','guarded','conditional','unknown')),sum(int(x['narrow'])>0 for x in items))
