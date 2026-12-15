"""Change only llvm.loop metadata on the two retained volume loops."""
from pathlib import Path
import sys,re,csv,types,itertools,json,subprocess as sp,statistics,collections
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/d/'scripts') for d in ('rt','agx')]
import column_replay as run
import family_air as fam
from image_view import stores
from distance import offsets
from program_pairs import info
r=root/'air/raw/volume';d=root/'air/artifacts/volume'
for p in (r,d):p.mkdir(exist_ok=True)
def annotate(s,counts):
    assert '!llvm.loop' not in s
    blocks=list(re.finditer(r'^([\w.]+):',s,re.M))
    latch=[]
    for i,k in enumerate(blocks[:-1]):
        text=s[k.start():blocks[i+1].start()]
        if 'call void @air.write_texture_3d' not in text:continue
        assert text.count('call void @air.write_texture_3d')==2
        following=s[blocks[i+1].start():blocks[i+2].start()]
        branch,=re.finditer(r'^  br i1 (%\w+), label %'+k[1]+r', label %common\.ret$',following,re.M)
        assert '16384' in following and text.rstrip().endswith('%'+blocks[i+1][1])
        latch.append(blocks[i+1].start()+branch.end())
    assert len(latch)==len(counts)==2
    n=max(map(int,re.findall(r'^!(\d+) =',s,re.M)))+1
    for pos,j in zip(latch[::-1],counts[::-1]):
        if not j:continue
        hint='"llvm.loop.unroll.disable"' if j==1 else f'"llvm.loop.unroll.count", i32 {j}'
        s=s[:pos]+f', !llvm.loop !{n}'+s[pos:]+f'\n!{n} = distinct !{{!{n}, !{n+1}}}\n!{n+1} = !{{!{hint}}}\n'
        n+=2
    return s
def inputs(h,route,variant,mode):
    orig=fam.raw(h,route)
    counts=tuple(int(q,16) for q in variant)
    s=annotate(orig,counts)
    assert re.sub(r', !llvm.loop !\d+','',s).startswith(orig)
    create=types.FunctionType(fam.compile_air.__code__,dict(fam.compile_air.__globals__,fa=run.out))
    return create(h,route,s,f'{h}-{route}-vol{variant}',mode)
def panel(h,route,kinds,mode):
    for k in kinds:inputs(h,route,k,mode)
def adapted(fn,**kw):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**kw))
def host():
    s=(run.out/'order.mm').read_text()
    test='assert([tag isEqualToString:@"msc"]);'
    assert s.count(test)==1
    s=s.replace(test,'assert([tag isEqualToString:@"msc"] || [tag isEqualToString:@"direct"] || [tag hasPrefix:@"msc-vol"] || [tag hasPrefix:@"direct-vol"]);')
    (d/'order.mm').write_text(s)
    for priv in [0,1]:
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={priv}','-I',root/'rt/src','-framework','Foundation','-framework','Metal',d/'order.mm','-o',d/f'order{priv}'],check=True)
def trial(h,route,kinds,fixture,private,reverse,mode,group='test'):
    tag=f'order{private}-vol-{h[:4]}-{fixture}-{route}-{group}-{reverse}'
    names=['msc']+([] if route=='msc' else [route])+[route+'-vol'+q for q in kinds]
    if reverse:names=names[::-1]
    if mode=='run' and not (r/tag/'times.csv').exists():
        adapted(run.execute,out=d,log=r)(h,tag,fixture,8,names)
    assert len({(d/tag/(k+'.list')).read_bytes() for k in names})==1
    ret=adapted(run.audit,out=d,log=r,write=adapted(run.write,log=r))(tag,mode)
    assert all(q[5] and q[6]==10 for q in ret)
    folder=d/tag
    for k in names:
        obj=info(folder/(k+'.metallib.archive.obj'))
        body=obj['main']
        sites=[t for t in stores(body) if t.dim=='3']
        spans=[(l,j) for j,l in offsets(body) if j>l and any(l<=q.pc<j for q in sites)]
        inner=[(l,j) for l,j in spans if not any(l<i<=p<j for i,p in spans)]
        print(k,len(sites),[(j-l,sum(l<=q.pc<j for q in sites)) for l,j in inner])
    return ret
if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='host':host()
        elif mode=='build':panel(run.g,'msc',['00','10','01','11'],mode)
        else:trial(run.g,'msc',['00','10','01','11'],0,1,0,mode)
