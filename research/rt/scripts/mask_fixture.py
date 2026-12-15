"""Use the existing HLSL mask body with the two WinMac counter and mask-tail forms."""
from mask_edit import *
import mask_run
d=mask_run.d
template='''  switch i32 %15, label %enter [
    i32 0, label %base
    i32 7, label %base
  ]

base:
  %prod = mul i32 %59, 5
  br label %resume

enter:
  br label %repeat

repeat:
  %cnt = phi i32 [ 0, %enter ], [ %inc, %repeat ]
  %sum = phi i32 [ 0, %enter ], [ %plus, %repeat ]
  %plus = add i32 %sum, %59
  %inc = add i32 %cnt, 1
  %normal = icmp eq i32 %inc, 5
  %limit = icmp ugt i32 %inc, 16383
  %done = or i1 %normal, %limit
  br i1 %done, label %resume, label %repeat

resume:
  %68 = phi i32 [ %prod, %base ], [ %plus, %repeat ]'''
def nested(single):
    if not single:return template
    return template.replace('icmp eq i32 %inc, 5','icmp ne i32 %inc, 5').replace('icmp ugt i32 %inc, 16383','icmp ult i32 %inc, 16384').replace('or i1 %normal','and i1 %normal').replace('%done, label %resume, label %repeat','%done, label %repeat, label %resume')
def fixture(single,extra):
    src=(d/'profile_pass1-typed.original.ll').read_text()
    src=src.replace('  %41 = call','  %dead = call i32 @air.simd_or.u.i32(i32 %.unpack)\n  %41 = call')
    header=src.index('\n50:')
    close=src.index('  %56 =',header)
    latch='%149' if single else '%roll'
    s=src[header:close].replace('%149',latch).replace('%155','%cleared')
    s=s.replace('  %51 =',f'  %it = phi i32 [ 0, %30 ], [ %step, {latch} ]\n  %51 =')
    src=src[:header]+s+src[close:]
    src=src.replace('%63 = icmp eq','%63 = icmp ne').replace('%63, label %149, label %64','%63, label %64, label %149')
    if extra:
        src=src.replace('  %68 = mul i32 %59, 5',nested(single)).replace(', %64 ]',', %resume ]')
    if single:
        tail='''  %cleared = xor i32 %61, %56
  %last = icmp eq i32 %56, %61
  %step = add i32 %it, 1
  %cap = icmp ugt i32 %step, 16383
  %stop = or i1 %last, %cap
  br i1 %stop, label %43, label %50'''
    else:
        tail='''  %last = icmp eq i32 %56, %61
  br i1 %last, label %43, label %roll

roll:
  %cleared = xor i32 %61, %56
  %step = add i32 %it, 1
  %cap = icmp ult i32 %step, 16384
  br i1 %cap, label %50, label %giveup

giveup:
  ret void'''
    return src[:src.index('  %154 =')]+tail+src[src.index('\n}\n'):]
def controls():
    for single in [False,True]:
        for extra in [False,True]:
            yield f'maskmodel_{int(single)}{int(extra)}',fixture(single,extra)
def build_models():
    src=d/'profile_pass1'
    for tag,text in controls():
        p=d/tag
        write(str(src),str(p),'verify',text)
        actual=p.with_suffix('.ll').read_text()
        g=Graph(actual,True)
        for m in g.masks():
            if m['kind']=='broadcast':print(m,decision(g,m))
        for action in ['lane','broadcast']:
            alt,w=rewrite(actual,action)
            assert len(w)==1,(tag,action,w)
            write(str(p),str(p)+'_'+action,'verify',alt)
def paths():
    return [str(d/'profile_pass1.metallib')]+[str(d/(t+s+'.metallib')) for t,_ in controls() for s in ['','_broadcast','_lane']]
if __name__=='__main__':
    if 'build' in sys.argv:build_models()
    if 'run' in sys.argv:mask_run.run(sys.argv[2],paths()[::(-1 if 'reverse' in sys.argv else 1)])
