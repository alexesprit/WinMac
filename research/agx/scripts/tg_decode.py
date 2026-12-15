"""Small template recognizer for 64-word probes. All offsets in bytes, k in words."""
forms={'r0':'0f0003001a0510a0','r1':'0f000300020500a0','w0':'1f00030003251020','w1':'1f00030003250020'}
fixed={int.from_bytes(bytes.fromhex(b),'little'):tag for tag,b in forms.items()}
mask=63 << 55
def candidates(code):
    for i in range(0,len(code)-7,2):
        window=int.from_bytes(code[i:i+8],'little')
        if (tag:=fixed.get(window & ~mask)) is not None:
            yield i,tag,(window & mask)>>55
def replace_word(code,i,k):
    assert 0<=k<64
    original=int.from_bytes(code[i:i+8],'little')
    assert original & ~mask in fixed
    return code[:i]+((original&~mask)|(k<<55)).to_bytes(8,'little')+code[i+8:]
