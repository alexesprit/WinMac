"""Transplant the earlier synthetic MSL density choice into the retained AIR body."""
from slice_build import *
from slice_run import run
extra_modes=['union','broadcast','lane','both','complete','adaptive','adaptive4','unguarded']
def variant(original,mode):
    if mode=='unguarded' or mode=='complete':
        value=original if mode=='unguarded' else extra(rewrite(original,'lane')[0],'clear')
        predicate='%slice53257 = icmp ne i32 %slice53256, 0'
        assert value.count(predicate)==1 and value.count('%slice53257')==11
        return value.replace(predicate,'%slice53257 = icmp eq i32 1, 1')
    assert mode in ['adaptive','adaptive4','adaptive12']
    value,w=rewrite(original,'broadcast')
    assert len(w)==1
    prefix='''  %wavebits = call i32 @air.simd_or.u.i32(i32 %slice53240)
  %weight = call i32 @air.popcount.i32(i32 %wavebits)
  %pop = call i32 @air.popcount.i32(i32 %slice53240)
  %longest = call i32 @air.simd_max.u.i32(i32 %pop)
'''
    if mode=='adaptive':
        prefix+='''  %cost = shl i32 %longest, 1
  %smart = icmp ugt i32 %weight, %cost
'''
    elif mode=='adaptive4':
        prefix+='''  %smart = icmp ult i32 %longest, 5
'''
    else:
        prefix+='''  %cost = add i32 %longest, 4
  %worth = icmp ugt i32 %weight, %cost
  %small = icmp ult i32 %longest, 12
  %smart = and i1 %worth, %small
'''
    before='  %slice53242 = call i32 @air.simd_or.u.i32(i32 %slice53240)'
    assert value.count(before)==1
    value=value.replace(before,prefix+'  %slice53242 = select i1 %smart, i32 %slice53240, i32 %wavebits')
    return value.replace('\nattributes #0','''
declare i32 @air.popcount.i32(i32) local_unnamed_addr #0
declare i32 @air.simd_max.u.i32(i32) local_unnamed_addr #2

attributes #0''')
def generate():
    before=(slice_dir/'union.ll').read_text()
    for mode in ['unguarded','complete','adaptive','adaptive4','adaptive12']:
        write(str(slice_dir/'union'),str(slice_dir/mode),'verify',variant(before,mode))
if __name__=='__main__':
    if 'build' in sys.argv:generate()
    if 'run' in sys.argv:run(sys.argv[2],'reverse' in sys.argv,8192,12,modes=extra_modes+['adaptive12'])
