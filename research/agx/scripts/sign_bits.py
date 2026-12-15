"""Only for the component-tagged G17S contexts in elementary_view."""
from elementary_view import groups,regions
def fields(op,m):
    assert 0<=m<=3
    if op in ('log','rsqrt') and m==3:return None # no positive test domain
    if op=='recip' and m&1:return None # size-changing controls
    if op in ('exp','log'):neg,absolute=(2,64),(3,128)
    elif op=='rsqrt':neg,absolute=(-1,8),(3,64)
    elif op=='recip':neg,absolute=None,(3,128)
    else:return None
    return [f for bit,f in zip([1,2],[neg,absolute]) if m&bit]
def predict(data,op,layout,j,off,mod):
    if layout=='save':
        site,=regions(data)
        assert site.pattern=='saved' and site.component==j
        ops=[site]
    else:
        assert layout=='full'
        ops,=groups(data)
    assert len(ops)==len(mod)
    raw=bytearray(data)
    for tag,m in zip(ops,mod):
        assert tag.function==op
        patches=fields(op,m)
        if patches is None:return
        for pos,bits in patches:
            at=tag.pc+6+pos
            assert not (raw[at]&bits)
            raw[at]|=bits
    return bytes(raw)

