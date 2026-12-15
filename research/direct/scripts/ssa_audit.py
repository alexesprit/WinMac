"""Recheck results. Distinguish the runner's expected bytes from peer output."""
from ssa_runs import *
from ssa_test import controls
from shapes import sha
from collections import Counter
import csv,json,statistics,re
sys.path.insert(0,str(root/'agx/scripts'))
from distance import offsets
from sync_view import windows

def compare(label,edge=False):
    base=pr/'raw'/label
    info=json.loads((base/'manifest.json').read_text())
    for name,value in info['libs'].items():assert sha(pr/'artifacts'/(name+'.metallib'))==value
    assert info['direct']==sha(root/'direct/artifacts/gemm.metallib')
    with (r/(label+'.csv')).open('w') as f:
        w=csv.writer(f)
        names=['dxil','candidate','reference','direct']
        w.writerow(['case','segments','pr_match','all_bytes_equal','guards',*names])
        for case in (edges if edge else numeric):
            p=base/case
            j=json.loads((p/'report.json').read_text())
            assert j['match']!=edge and j['device']=='Apple M5 Pro'
            runs=j['runs']
            assert set(runs)==set(names)
            assert len({sha(p/(n+'.bin')) for n in names})==1
            assert all(v['diff']['guards_intact'] and v['stable'] for v in runs.values())
            assert all(len(v['samples_ms'])==int(info['argv'][4]) and min(v['samples_ms'])>0 for v in runs.values())
            w.writerow([case,j['segments'],j['match'],True,True,*[round(1000*statistics.median(runs[n]['samples_ms']),3) for n in names]])
    print(label,'verified')
def native():
    rows=[]
    for h in range(3):
        for name,msc,direct in zip(['plain','bounds','read','both'],['tagged','srctag','srv','srcsrv'],['ssa','ssaB','ssaR','ssaBR']):
            program=(d/f'h{h}-{name}.ssa').read_text()
            calls=Counter(re.findall(r' call (dx\.op\.[^ ]+)',program))
            dx=(work/f'h{h}-{msc}.dxil.dis').read_text()
            assert Counter(re.findall(r'\bcall [^@\n]+@(dx\.op\.[^(]+)\(',dx))==calls,(h,name)
            signatures=[]
            for label in [msc,direct,direct+'C']:
                stem=f'h{h}-{label}'
                if label==msc:text=(work/(stem+'-typed.original.ll')).read_text()
                elif label.endswith('C'):text=(d/(stem+'-clean.ll')).read_text()
                else:text=(work/(stem+'.ll')).read_text()
                assert 'dx.op' not in text
                counts=Counter(re.findall(r'\bcall [^@\n]+@air\.([^(]+)\(',text))
                sig=[counts[op] for op in ['fma.f32','wg.barrier','atomic.fence','read_texture_buffer_1d.v4f32',
                                      'write_texture_buffer_1d.v4f32','fence_texture_buffer_1d']]
                signatures.append(sig)
                file=work/(stem+'.metallib.archive.bin')
                buf=file.read_bytes()
                back=[pc-end for pc,end in offsets(buf) if pc>end]
                near=Counter(op for _,op,_ in windows(buf))
                rows.append([stem,calls['dx.op.tertiary.f32'],*sig,near['tg'],near['rendezvous'],len(buf),sha(file),' '.join(map(str,back))])
            assert signatures[0]==signatures[1]==signatures[2],(h,name,signatures)
    assert len(set(row[-2] for row in rows))==len(rows)
    with (r/'module-region.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('stem ssa_fma air_fma wg atomic tex_read tex_write tex_fence tg_window rendezvous_window bytes sha back'.split())
        w.writerows(rows)
    print('verified 12 SSA/DXIL operation inventories and',len(rows),'native hashes')
if __name__=='__main__':
    controls()
    for label in ['ssaPilot','ssaFull','ssaReverse']:audit(label)
    compare('ssaLong')
    compare('ssaEdge',True)
    native()
