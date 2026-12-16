"""Evidence that the tested schedules contain the intended operations.
Scan the linked helper closure of the AIR entry. Static counts only.
"""
from matrix_inputs import *
sys.path.insert(0,str(root/'agx/scripts'))
from matrix_regions import scan
def air_paths(p):
    bodies=dict(re.findall(r'^define [^\n@]*@([^(]+)\((.*?\n\})',p.read_text(),re.S|re.M))
    def run(name):
        seen=set();ops=Counter();todo=[name]
        while todo:
            n=todo.pop()
            if n in seen:continue
            seen.add(n)
            for f in re.findall(r'\bcall [^\n@]*@([^ (]+)',bodies[n]):
                if f in bodies:todo.append(f)
                else:ops[f]+=1
        markers=['matrix_8x8_multiply','matmul2d_op_run','simd_shuffle','read_texture_buffer','write_texture_buffer','get_coordinate']
        return [len(seen),*[sum(v for name,v in ops.items()if k in name)for k in markers]]
    return run
def compare_grid(task):
    out=[];checks=[]
    for label,tag,stress,split in [('timingGrid','g1','stressGrid','splitGrid'),('timingEq','eq2','stressEq','splitEq'),('timingTC','tt2','stressTC','splitTC')]:
        f=data/tag/'shader.ll';counts=air_paths(f)
        for item in rows(raw/label/'native.csv'):
            path=item['name'];h,key=path.split('.')[0].split('-')
            p=data/label/(path+'.archive.bin')
            assert sha(p)==item['main']
            b=p.read_bytes()
            hits=Counter(r[-1]for r in scan(b))
            if key in ('current','fp16'):ir=['']*7
            else:ir=counts(key)
            out.append([label,h,key,*ir,len(b),hits['sg-h'],hits['sg-f'],hits['tile'],hits['rejected'],sha(p)])
            if key not in ('current','fp16'):
                assert (ir[1]>0)==key.startswith('sg')==(hits['sg-h']+hits['sg-f']>0)
                assert (ir[2]>0)==key.startswith('mp')==(hits['tile']>0)
            else:assert not hits['sg-h']+hits['sg-f']+hits['tile']
        for sample in (label,stress,split):
            dct=defaultdict(dict)
            for q in rows(raw/sample/'differences.csv'):
                p=tuple(list(q.values())[:7])
                dct[p][q['variant']]=list(q.values())[-1]
            assert all(p['current']==p['fp16'] for p in dct.values())
            prior=next(s+'Order'for s in ('timing','stress','split')if sample.startswith(s))
            original=defaultdict(dict)
            for q in rows(raw/prior/'differences.csv'):
                original[tuple(list(q.values())[:7])][q['variant']]=q['digest']
            assert set(original)==set(dct)
            for k in list(next(iter(dct.values()))):
                source='mp16'if k in ('mp16','mpr16','mpd16','mpt16','mpc16')else 'fp16'
                if k in ('sgr08','sgr16','mxh16','sgb08','mxf08','mxu08','mxb08','mxj08','sgrev'):source='mxrdna'
                n=sum(p[k]!=original[key][source]for key,p in dct.items())
                checks.append([sample,k,source,len(dct),n])
    save(raw/'grid-stages.csv','study h key functions sg mpp shuffle read write coordinate bytes sg_h sg_f tile loose digest',out,task)
    save(raw/'grid-references.csv','study key reference arrays different',checks,task)
    print(len(out),'bodies',len(checks),'cross-checks',len([r for r in checks if r[-1]]),'inconsistent')
    for q in out:
        if q[1]=='h0'and q[0]=='timingTC':print(q[2],*q[3:-2])
    assert not any(r[-1]for r in checks)
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);compare_grid(task)
