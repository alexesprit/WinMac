"""Opt-in AIR edits. Preserve SSA numbering and every guard. No implicit binding claims."""
from mask_guard import *
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
def rewrite(text,action='lane'):
    # Input is valid typed AIR from Apple's IR printer. Only a single kernel.
    if text.count('define ')!=1 or '!air.kernel' not in text:return text,[]
    g=Graph(text,True)
    edits={};witness=[]
    for x in g.masks():
        if x['kind']!='broadcast':continue
        why,rec=decision(g,x)
        if not rec:continue
        union,bc,source,state=rec
        changes={bc:state}
        if action=='lane':
            changes[union]=source
            # Also retire only an exactly matching unused immediate predecessor.
            instrs=g.lines[g.block[union]]
            k=instrs.index(union)
            if k and g.s[instrs[k-1]]==g.s[union] and not g.users[instrs[k-1]]:
                changes[instrs[k-1]]=source
        else:assert action=='broadcast'
        if edits.keys()&changes.keys():return text,[]
        edits.update(changes)
        witness.append(rec)
    original=text
    for v,src in edits.items():
        row='  '+v+' = '+g.s[v]+'\n'
        if text.count(row)!=1:return original,[]
        text=text.replace(row,'  '+v+' = or i32 '+src+', 0\n')
    return text,witness
