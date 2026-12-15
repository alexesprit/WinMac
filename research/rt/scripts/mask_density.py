"""Experimental uniform choice, downstream from the matched AIR guard.
Requires the same external assumptions as mask_guard. No automatic runtime use.
"""
from mask_edit import *
def choose(text,mode):
    if '%study.' in text:return text,[]
    edited,sites=rewrite(text,'broadcast')
    if not sites:return text,[]
    for idx,(union,bc,own,phi) in enumerate(sites):
        old=f'  {union} = call i32 @air.simd_or.u.i32(i32 {own})\n'
        if edited.count(old)!=1:return text,[]
        p=f'%study.{idx}.'
        code=f'''  {p}bits = call i32 @air.simd_or.u.i32(i32 {own})
  {p}weight = call i32 @air.popcount.i32(i32 {p}bits)
  {p}pop = call i32 @air.popcount.i32(i32 {own})
  {p}max = call i32 @air.simd_max.u.i32(i32 {p}pop)
'''
        if mode in ('three8','three4'):
            cap=9 if mode=='three8' else 5
            code+=f'''  {p}cost = mul i32 {p}max, 3
  {p}worth = icmp ugt i32 {p}weight, {p}cost
  {p}small = icmp ult i32 {p}max, {cap}
  {p}choice = and i1 {p}worth, {p}small
'''
        elif mode=='four' or mode=='two':
            factor=4 if mode=='four' else 2
            code+=f'''  {p}cost = mul i32 {p}max, {factor}
  {p}choice = icmp ugt i32 {p}weight, {p}cost
'''
        else:raise ValueError(mode)
        code+=f'  {union} = select i1 {p}choice, i32 {own}, i32 {p}bits\n'
        edited=edited.replace(old,code)
    for key,flags in [('popcount.i32','nounwind readnone'),('simd_max.u.i32','convergent nounwind')]:
        sig=f'declare i32 @air.{key}(i32)'
        if '@air.'+key+'(' in text:
            match=re.search(re.escape(sig)+r' local_unnamed_addr (#\d+)\n',text)
            if not match or 'attributes '+match[1]+' = { '+flags+' }' not in text:return text,[]
        else:
            at=edited.find('\nattributes #')
            if at==-1:return text,[]
            edited=edited[:at]+'\n'+sig+' local_unnamed_addr '+flags+'\n'+edited[at:]
    return edited,sites
