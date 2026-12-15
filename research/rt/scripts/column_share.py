"""Distribute 68 z values of a selected writer over an entire 32-lane group."""
from column import *
def share(c,kind,route):
    assert kind in ('team','reject')
    lane='%simd' if route=='direct' else '%3'
    # There is one complete 8x4 group. Its thread numbers need only be a
    # permutation of 0..31. Ballot and shuffle always use SIMD positions.
    original=c.s
    vals={}
    shuffles=''
    for i,(x,ty) in enumerate(c.args.items()):
        key=f'%co.p{i}'
        bit='%co.cutoff' if x==c.limit else x
        if ty=='float':
            shuffles+=f'  {key}.in = bitcast float {bit} to i32\n'
            bit=key+'.in'
        shuffles+=f'  {key}.bits = call i32 @air.simd_shuffle.u.i32(i32 {bit}, i16 %co.src)\n'
        if ty=='float':
            shuffles+=f'  {key} = bitcast i32 {key}.bits to float\n'
            vals[x]=key
        else:vals[x]=key+'.bits'
    head=c.end.replace('label '+c.stop+'\n','label %co.join\n').replace('  br label '+c.start+'\n','  br label %co.join\n')
    assert head.count('label %co.join')==3
    slow=swap(c.loop,{c.setup:'%co.slow',c.initial:'%co.start',c.limit:'%co.cutoff'})
    assert slow.count('%co.slow')>=2
    gate='  %co.ok = icmp eq i32 %co.start, 0'
    if kind=='reject':
        gate=f'''  %co.ready = icmp eq i32 %co.start, 0
  %co.limit = icmp ult i32 {lane}, 31
  %co.ok = and i1 %co.ready, %co.limit'''
    segment=f'''co.join:
  %co.writer = phi i1 [ false, {c.from0} ], [ false, {c.from1} ], [ true, {c.setup} ]
  %co.start = phi i32 [ 0, {c.from0} ], [ 0, {c.from1} ], [ {c.initial}, {c.setup} ]
  %co.cutoff = phi i32 [ 0, {c.from0} ], [ 0, {c.from1} ], [ {c.limit}, {c.setup} ]
{gate}
  %co.valid = call i32 @air.simd_ballot.i32(i1 %co.ok)
  %co.whole = icmp eq i32 %co.valid, -1
  br i1 %co.whole, label %co.seed, label %co.slow

co.slow:
  br i1 %co.writer, label {c.start}, label {c.stop}

co.seed:
  %co.set = call i32 @air.simd_ballot.i32(i1 %co.writer)
  %co.empty = icmp eq i32 %co.set, 0
  br i1 %co.empty, label {c.stop}, label %co.next

co.next:
  %co.mask = phi i32 [ %co.set, %co.seed ], [ %co.rest, %co.done ]
  %co.low = call i32 @air.ctz.i32(i32 %co.mask, i1 false)
  %co.src = trunc i32 %co.low to i16
{shuffles}  %co.upper = add i32 {lane}, 32
{c.gen("lo",lane,vals)}{c.gen("hi","%co.upper",vals)}  %co.writeTail = icmp ult i32 {lane}, 4
  br i1 %co.writeTail, label %co.tail, label %co.done

co.tail:
  %co.last = add i32 {lane}, 64
{c.gen("tail","%co.last",vals)}  br label %co.done

co.done:
  %co.minus = add i32 %co.mask, -1
  %co.rest = and i32 %co.minus, %co.mask
  %co.more = icmp ne i32 %co.rest, 0
  br i1 %co.more, label %co.next, label {c.stop}

'''
    result=original.replace(c.entry,head+segment+slow)
    assert result!=original and 'declare i32 @air.ctz.i32' in result
    if route=='msc':
        u=one(result,r'^!\d+ = !\{i32 3, !"air.thread_index_in_threadgroup".*!"air.arg_unused"\}$')
        result=result.replace(u,u.replace(', !"air.arg_unused"',''))
    assert 'declare i32 @air.simd_shuffle' not in result
    return result.replace('declare i32 @air.ctz.i32','''declare i32 @air.simd_shuffle.u.i32(i32, i16) convergent nounwind
declare i32 @air.simd_ballot.i32(i1) convergent nounwind
declare i32 @air.ctz.i32''')
