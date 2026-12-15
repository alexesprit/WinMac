"""Experimental variants for a single verified loop. Leave the WinMac backend untouched."""
from rows_model import *
from passes import optimize
def body(g,kills):
    return [v for v in g.lines[header] if v not in kills and not g.s[v].startswith('phi ')]
def emit(g,v,alias):
    return '  '+replace((v+' = ' if v.startswith('%') else '')+g.s[v],alias)+'\n'
def lookup(info,mode):
    text,g,kills,cols,channels,ptr,_=info
    prefix,old=text.split('\nslice53749:')
    old,rest=old.split('\nslice53837:')
    phi=old[:old.index('  %slice53753 =')]
    out=prefix+'\nslice53749:'+phi
    if mode=='wrong':
        edits={v:c[0] for v,c in cols.items()}
    else:
        # Do not speculate a read at index 8. Out-of-domain indices must
        # use row 0, including repeated passes through the tail.
        out+=f'''  %validrow = icmp ult i32 {index}, 8
  %row = select i1 %validrow, i32 {index}, i32 0
  %wordoffset = shl i32 %row, 3
  %srcword = getelementptr i32, i32 addrspace(1)* {ptr}, i32 %wordoffset
'''
        edits={v:f'%channel{c}' for v,c in channels.items()}
        if mode=='vector':
            out+='''  %srcrow = bitcast i32 addrspace(1)* %srcword to <4 x i32> addrspace(1)*
  %coefficients = load <4 x i32>, <4 x i32> addrspace(1)* %srcrow, align 4
'''
            for c in range(4):
                out+=f'  %channel{c} = extractelement <4 x i32> %coefficients, i32 {c}\n'
        elif mode=='scalar':
            for c in range(4):
                out+=f'''  %src{c} = getelementptr i32, i32 addrspace(1)* %srcword, i32 {c}
  %channel{c} = load i32, i32 addrspace(1)* %src{c}, align 4
'''
        else:raise ValueError(mode)
    out+=''.join(emit(g,v,edits) for v in body(g,kills))
    return out+'\nslice53837:'+rest
def peel(info):
    text,g,kills,cols,channels,ptr,_=info
    prefix,old=text.split('\nslice53749:')
    old,rest=old.split('\nslice53837:')
    phis=[v for v in g.lines[header] if g.s[v].startswith('phi ')]
    assert g.lines[header][:3]==phis
    carried={};start={}
    for k in phis:
        m=re.fullmatch(r'phi i32 \[ ('+var+r'), %slice53749 \], \[ (\S+), %slice53689 \]',g.s[k])
        assert m
        carried[k],start[k]=m.groups()
    assert start[index]=='1' and g.s[carried[index]]=='add i32 '+index+', 1'
    assert g.s['%slice53834']=='add i32 %slice53750, 1' and start['%slice53750']=='0'
    assert g.s['%slice53835']=='icmp ugt i32 %slice53834, 16383'
    assert g.s['%slice53836']=='or i1 %slice53833, %slice53835'
    for k in g.lines[header]:
        assert all(g.block[u]==header or (k,u)==('%slice53831','%slice53838') for u in g.users[k])
    ops=body(g,kills)
    assert g.s[ops[-1]]=='br i1 %slice53836, label %slice53837, label %slice53749'
    assert prefix.count(header)==1
    out=prefix.replace(header,'%peel1')
    extra=[]
    for n in range(1,8):
        edits={**start,header:f'%peel{n+1}' if n<7 else header}
        edits.update({v:f'%p{n}'+v[1:] for v in ops if v.startswith('%')})
        edits.update({k:c[n] for k,c in cols.items()})
        out+=f'\npeel{n}:\n'+''.join(emit(g,v,edits) for v in ops)
        start={k:edits[v] for k,v in carried.items()}
        extra.append(f'[ {edits["%slice53831"]}, %peel{n} ]')
    out+='\nslice53749:\n'
    for k in phis:
        out+=f'  {k} = phi i32 [ {carried[k]}, {header} ], [ {start[k]}, %peel7 ]\n'
    edits={k:c[0] for k,c in cols.items()}
    out+=''.join(emit(g,v,edits) for v in ops)
    needle='[ %slice53831, %slice53749 ]'
    assert rest.count(needle)==1
    return out+'\nslice53837:'+rest.replace(needle,', '.join(extra+[needle]))
def name(original,mode):
    return original if not mode else original+'-'+mode
def variants(models,wrong=True):
    for k,info in models.items():
        yield k,k,info[0]
        for mode in ['scalar','vector','peel']+(['wrong'] if wrong else []):
            yield k,name(k,mode),peel(info) if mode=='peel' else lookup(info,mode)
def build(mode):
    for k,key,text in variants(model('audit')):
        data=(sm.slice_dir/(k+'.metallib')).read_bytes()
        if k!=key:data,text=optimize(data,'dce,verify',text)
        lib=dest/(key+'.metallib');ir=dest/(key+'.ll')
        if mode=='run':
            lib.write_bytes(data);ir.write_text(text)
        else:
            assert mode=='audit' and data==lib.read_bytes() and text==ir.read_text()
        print(key,len(data),text.count(' = select '),text.count(' = load '))
if __name__=='__main__':build(sys.argv[1])
