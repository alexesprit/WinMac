"""Keep original named values intact and put unnamed ones back in definition order."""
from resolve_delay import *
def restore(src,stage):
    ordered=[]
    for line in src.splitlines():
        if line.startswith('define void @main('):
            ordered.extend(re.findall(r'%study\.(\d+)\b',line))
        elif m:=re.match(r'^(?:  %study\.(\d+) =|study\.(\d+):)',line):ordered.append(m[1] or m[2])
    assert set(ordered)=={str(i) for i in range(len(ordered))}
    mapping={n:str(i) for i,n in enumerate(ordered)}
    if stage=='msc':
        assert 'study.9:\n' in src
        src=src.replace('study.9:\n','')
    return re.sub(r'\bstudy\.(\d+)\b',lambda m:mapping[m[1]],src)
def prepare_restored():
    for stage in stages:
        for k in ['rename','delay','loads']:
            s=restore((ob/(stage+'-'+k+'.ll')).read_text(),stage)
            if k=='rename':assert code(stage)==s
            name=ob/(stage+'-n'+k)
            emit(stage,s,name)
            if k=='rename':assert sha(name.with_suffix('.metallib'))==sha(ob/(stage+'-plain.metallib'))
def batch(stage):
    return [(stage,'original',paths[stage])]+[(stage,'n'+k,ob/(stage+'-n'+k+'.metallib')) for k in ['rename','delay','loads']]
def audit_delays(tag):
    z={w[3]:w for w in timings(tag)}
    assert z['original'][-1]==z['nrename'][-1]
    stage=z['original'][2]
    assert z['original'][-1]==sha(Path(str(paths[stage])+'.archive.bin'))
    return z
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare_restored()
    if sys.argv[1] in ('run','audit'):
        for m in map(int,sys.argv[2:]):
            for stage in stages:
                for side in ('fwd','rev'):
                    tag=f'number-{stage}-{m}-{side}'
                    if sys.argv[1]=='run' and not (rr/tag/'results.csv').exists():measure(tag,m,batch(stage)[::1 if side=='fwd' else -1])
                    audit_delays(tag)
