"""Verify each published two-way comparison against direct and upstream payloads."""
from light_graph import *
from shapes import sha
import json,statistics
sys.path.insert(0,str(root/'agx/scripts'))
from distance import offsets
from sync_view import windows
replay=root/'replay'
raw=replay/'raw'
jobs=[
  "ssalight0 hair-v2 light-hair-2 8 center",
  "ssalight2 hair-v2 light-hair-2 112 full multi center scattered corner edge",
  "ssalightN A-nohair light-nohair-0 112 empty",
  "ssalightA A-hair light-hair-0 112 full multi center scattered corner edge",
  "ssalightBack light-hair-2 hair-v2 112 edge corner scattered center multi full",
  "ssalightRaw hair-v2 light-hair-2-raw 120 full multi scattered",
  "ssalightClean hair-v2 light-msc-clean 120 full multi scattered",
  "ssalightPair light-msc-clean light-hair-2 120 full multi scattered",
  "ssalightDirect light-hair-2-raw light-hair-2 120 multi full",
  "ssalightId hair-v2 light-msc-id 80 full multi",
  "ssalightGvn light-msc-id light-msc-gvn 96 full multi",
  "ssalightCfg light-msc-id light-msc-cfg 96 full multi",
  "ssalightEager light-hair-2 light-hair-2-eager 96 full multi",
  "ssalightTop light-hair-2-eager light-hair-2-top 96 full multi",
  "ssalightLate light-hair-2 light-hair-2-late 96 full multi",
  "ssalightTable light-hair-2-late light-hair-2-table 96 full multi"
]

def run(steps):
    for job in steps:
        label,original,other,count,*cases=job.split()
        with (raw/(label+'.log')).open('x') as log:
            sp.run([sys.executable,replay/'scripts/run.py',*job.split()],stdout=log,stderr=sp.STDOUT,check=True)
        print(label,flush=True)
def audit(steps,out):
    seen={}
    with (r/(out+'.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow('job pattern first second samples tiles shadow bytes sha first_us second_us'.split())
        for job in steps:
            label,original,other,count,*cases=job.split()
            dest=raw/label;info=json.loads((dest/'manifest.json').read_text())
            assert info['argv'][1:]==job.split() and info['tool']==sha(a/'tool/target/frame-replay')
            assert info['libs']=={k:sha(a/(k+'.metallib')) for k in [original,other]}
            for case in cases:
                p=dest/case
                doc=json.loads((p/'report.json').read_text())
                multi=case=='multi'
                assert doc['match'] and doc['synthetic'] and doc['bounded_match'] and doc['second_word_match']
                assert doc['hair']==(case!='empty') and doc['pattern']==('center' if multi else case)
                assert doc['active_lights']==1+int(multi) and doc['no_light_tiles']==0
                assert 0<doc['active_tiles']<=104*58
                assert doc['allocated_tiles']==doc['active_tiles']*doc['active_lights']
                assert doc['disabled_tiles']==doc['active_tiles']*int(multi)
                assert doc['patterned_checked']==doc['packed_checked']==multi
                assert len(doc['responses'])==doc['active_lights'] and min(doc['responses'])>0
                assert sum(doc['responses'])==doc['shadow_response']
                if multi:assert doc['responses']==[50688,42240]
                size=832*464*8*doc['active_lights']
                digest=sha(p/'original.bin')
                assert (p/'original.bin').stat().st_size==size and digest==sha(p/'candidate.bin')
                assert seen.setdefault(case,digest)==digest
                med=[]
                for k in ['original','candidate']:
                    report=doc['runs'][k]
                    samples=report['samples_ms']
                    assert not report['changed'] and len(samples)==int(count) and min(samples)>0
                    v=statistics.median(samples)
                    assert abs(v-report['gpu_median_ms'])<1e-9
                    med.append(round(v*1000,3))
                w.writerow([label,case,original,other,count,doc['active_tiles'],doc['shadow_response'],size,digest,*med])
    print(out,'passed',sum(len(job.split())-4 for job in steps),'pairs',len(seen),'unique input cases')
def native(steps,out,extract):
    names=sorted({name for job in steps for name in job.split()[1:3]})
    if extract:
        with (r/(out+'-extract.log')).open('w') as f:
            sp.run([root/'agx/scripts/extract',*[a/(n+'.metallib.archive') for n in names]],stdout=f,stderr=f,check=True)
    with (r/(out+'-stages.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow('label library_bytes sampler_loads loads total_air_calls ballot group fma samples compare atomic native_bytes tg_anchors back_jumps sha'.split())
        for name in names:
            lib=a/(name+'.metallib')
            main=a/(name+'.metallib.archive.bin')
            ll=(d/(name+'-final.ll')) if name.startswith('light-') else a/(name+'-typed.original.ll')
            text=ll.read_text()
            calls=Counter(re.findall(r'\bcall [^@\n]+@air\.([^(]+)\(',text))
            def total(prefix):return sum(n for k,n in calls.items() if k.startswith(prefix))
            buf=main.read_bytes()
            tg=sum(op=='tg' for _,op,_ in windows(buf))
            back=sum(pc>target for pc,target in offsets(buf))
            w.writerow([name,lib.stat().st_size,text.count('load %struct._sampler_t '),text.count(' = load '),
                total(''),total('simd_ballot'),total('wg.barrier'),total('fma.f32'),total('sample_texture'),
                total('sample_compare'),total('atomic.global'),len(buf),tg,back,sha(main)])
    print(len(names),'stages')
def check():
    audit(jobs,'light-pairs')
    native(jobs,'light-pairs',False)
    assert sha(a/'hair-v2.metallib.archive.bin')==sha(a/'light-msc-id.metallib.archive.bin')
    for name,ref in [('hair-0','A-hair'),('hair-2','hair-v2'),('nohair-0','A-nohair')]:
        inventory(d/('light-'+name+'.ssa'),ref)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='run':run(jobs)
        elif arg=='extract':native(jobs,'light-pairs',True)
        elif arg=='check':check()
        else:raise ValueError(arg)
